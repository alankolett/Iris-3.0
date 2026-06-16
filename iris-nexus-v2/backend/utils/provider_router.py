"""
IRIS NEXUS 2.0 — Provider Router (Phase 5)
Tries providers in order: Gemini Flash → Groq → fallback error.
Includes retry logic and response cleaning.
"""
import asyncio
import os
import time
from typing import Any


class ProviderRouter:
    def __init__(self):
        self._gemini_key = os.getenv("GEMINI_API_KEY", "")
        self._groq_key   = os.getenv("GROQ_API_KEY", "")
        self._providers  = self._build_providers()

    def _build_providers(self) -> list:
        providers = []
        if self._gemini_key:
            providers.append(("gemini", self._call_gemini))
            
        # Parse comma-separated Groq keys (or a single key)
        raw_groq = os.getenv("GROQ_API_KEY", "")
        groq_keys = [k.strip() for k in raw_groq.split(",") if k.strip()]
        
        for i, key in enumerate(groq_keys):
            # Use default argument capture for key in the lambda
            providers.append((
                f"groq_{i+1}", 
                lambda s, u, t, m, k=key: self._call_groq(s, u, t, m, api_key=k)
            ))
            
        return providers

    async def complete(
        self,
        system: str,
        user: str,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> str:
        if not self._providers:
            return '{"intent":"no_api_key","reasoning":"No API keys set in .env","confidence":0,"confirm_required":false,"steps":[]}'

        last_error = ""
        for name, fn in self._providers:
            for attempt in range(2):   # 2 attempts per provider
                try:
                    result = await asyncio.wait_for(
                        fn(system, user, temperature, max_tokens),
                        timeout=20.0,
                    )
                    if result:
                        return result
                except asyncio.TimeoutError:
                    last_error = f"{name} timed out"
                    break
                except Exception as e:
                    last_error = f"{name}: {e}"
                    if attempt == 0:
                        await asyncio.sleep(0.5)

        return f'{{"intent":"provider_error","reasoning":"All providers failed: {last_error}","confidence":0,"confirm_required":false,"steps":[]}}'

    # ── Gemini ────────────────────────────────────────────────────────────────

    async def _call_gemini(
        self, system: str, user: str, temperature: float, max_tokens: int
    ) -> str:
        import google.generativeai as genai
        genai.configure(api_key=self._gemini_key)

        loop = asyncio.get_event_loop()
        model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            system_instruction=system,
        )
        response = await loop.run_in_executor(
            None,
            lambda: model.generate_content(
                user,
                generation_config=genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            ),
        )
        return response.text.strip()

    # ── Groq ──────────────────────────────────────────────────────────────────

    async def _call_groq(
        self, system: str, user: str, temperature: float, max_tokens: int, api_key: str
    ) -> str:
        from groq import AsyncGroq
        client = AsyncGroq(api_key=api_key)
        resp = await client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": user},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content.strip()
