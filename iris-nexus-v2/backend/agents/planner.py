"""
IRIS NEXUS 2.0 — Planner Agent (Phase 5)
NLP intent parser + multi-AI provider router.
Injects memory context into every prompt so IRIS remembers past actions.
"""
import json
import os
import re
import time
from typing import Any

from utils.provider_router import ProviderRouter


# ── Tool catalogue (what the planner knows about) ─────────────────────────────
TOOL_CATALOGUE = """
Available tools:
- app_control   : open, close, focus desktop applications (params: app, action)
- file_ops      : read, write, append, move, copy, delete, list, search files (params: action, path, content?)
- web_search    : search web, open browser, summarize page (params: query or url, action?)
- terminal      : run shell commands safely (params: command)
- clipboard     : read or write clipboard (params: action, text?)
- system_control: take screenshots, mute volume (params: action="screenshot" | "mute" | "volume_up" | "volume_down")
""".strip()

SYSTEM_PROMPT = f"""You are IRIS, an AI agent that converts user commands into executable step plans.

{TOOL_CATALOGUE}

Rules:
1. Respond ONLY with valid JSON — no markdown, no preamble.
2. Always set confidence 0.0–1.0 (how sure you are this plan is correct).
3. Set confirm_required: true for destructive actions (delete, format, shutdown, rm).
4. Steps must have: tool (string), params (object), description (string).
5. If you cannot fulfill the request, return steps: [] and explain in reasoning.
6. Use memory context below to personalize responses (preferred apps, recent actions, etc).

Response schema:
{{
  "intent": "short_snake_case_label",
  "reasoning": "one sentence explanation",
  "confidence": 0.95,
  "confirm_required": false,
  "steps": [
    {{"tool": "app_control", "params": {{"app": "notepad", "action": "open"}}, "description": "Open Notepad"}}
  ]
}}"""


class PlannerAgent:
    def __init__(self):
        self.router = ProviderRouter()

    async def build_plan(
        self,
        user_text: str,
        memory_context: list[str] | None = None,
    ) -> dict[str, Any]:
        context_block = ""
        if memory_context:
            context_block = "\n\nMemory context (use if relevant):\n" + "\n".join(
                f"  • {m}" for m in memory_context
            )

        prompt = f"{user_text}{context_block}"

        raw = await self.router.complete(
            system=SYSTEM_PROMPT,
            user=prompt,
            temperature=0.2,
        )

        return self._parse(raw, user_text)

    def _parse(self, raw: str, original: str) -> dict[str, Any]:
        # strip markdown fences if model wrapped in ```json
        clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.MULTILINE)
        try:
            plan = json.loads(clean)
            # validate required keys
            plan.setdefault("intent", "unknown")
            plan.setdefault("reasoning", "")
            plan.setdefault("confidence", 0.5)
            plan.setdefault("confirm_required", False)
            plan.setdefault("steps", [])
            return plan
        except json.JSONDecodeError:
            return {
                "intent": "parse_error",
                "reasoning": f"AI response was not valid JSON: {raw[:120]}",
                "confidence": 0.0,
                "confirm_required": False,
                "steps": [],
            }
