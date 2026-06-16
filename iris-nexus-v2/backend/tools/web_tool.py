"""
IRIS NEXUS 2.0 — WebTool (Phase 2 upgrade)
Web search using DuckDuckGo HTML scrape (more reliable than the JSON API),
page fetch with requests + playwright fallback, AI summarization,
and open_browser to launch a URL in the default browser.
"""

import os
import re
import subprocess
import webbrowser
from typing import Any

import requests

from tools.registry import BaseTool
from utils.provider_router import ProviderRouter

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    )
}


class WebTool(BaseTool):
    name = "web_search"
    description = "Search the web, fetch pages, summarize content, open URLs in browser"
    actions = ["search", "fetch_page", "summarize", "open_browser"]

    def __init__(self):
        self.router = ProviderRouter()

    async def execute(self, params: dict[str, Any]) -> str:
        action = params.get("action", "")

        if action == "search":
            return await self._search(
                params.get("query", ""),
                summarize=params.get("summarize", True),
            )
        elif action == "fetch_page":
            return await self._fetch(params.get("url", ""))
        elif action == "summarize":
            return await self._summarize(params.get("text", ""), params.get("context", ""))
        elif action == "open_browser":
            return self._open_browser(params.get("url", ""))
        return f"Unknown action: {action}"

    # ── Search ───────────────────────────────────────────────────────────────

    async def _search(self, query: str, summarize: bool = True) -> str:
        if not query:
            return "No search query provided"

        raw = self._ddg_html(query) or self._ddg_api(query)

        if not raw or len(raw.strip()) < 30:
            return f"No results found for '{query}'. Try rephrasing."

        if not summarize:
            return raw[:2000]

        return await self._summarize(raw, context=f"Search query: {query}")

    def _ddg_html(self, query: str) -> str:
        """Scrape DuckDuckGo HTML search results — more reliable than JSON API."""
        try:
            resp = requests.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                headers=HEADERS,
                timeout=12,
            )
            # Extract result snippets
            snippets = re.findall(
                r'class="result__snippet"[^>]*>(.*?)</a>',
                resp.text, re.DOTALL
            )
            # Strip HTML tags from snippets
            clean = [re.sub(r"<[^>]+>", "", s).strip() for s in snippets[:8]]
            return "\n".join(c for c in clean if len(c) > 20)
        except Exception as e:
            print(f"[WebTool] DDG HTML scrape failed: {e}")
            return ""

    def _ddg_api(self, query: str) -> str:
        """DuckDuckGo instant answer JSON API — fallback."""
        try:
            resp = requests.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"},
                headers=HEADERS,
                timeout=10,
            )
            data = resp.json()
            abstract = data.get("AbstractText", "")
            related = [r.get("Text", "") for r in data.get("RelatedTopics", [])[:5] if isinstance(r, dict)]
            return (abstract + "\n" + "\n".join(related)).strip()
        except Exception as e:
            print(f"[WebTool] DDG API failed: {e}")
            return ""

    # ── Fetch page ───────────────────────────────────────────────────────────

    async def _fetch(self, url: str) -> str:
        if not url:
            return "No URL provided"
        if not url.startswith("http"):
            url = "https://" + url

        # Simple HTTP fetch first
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            text = re.sub(r"<style[^>]*>.*?</style>", " ", resp.text, flags=re.DOTALL)
            text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) > 200:
                return text[:5000]
        except Exception:
            pass

        # Playwright fallback for JS-heavy pages
        try:
            from playwright.async_api import async_playwright
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, timeout=20000)
                await page.wait_for_load_state("networkidle", timeout=10000)
                text = await page.inner_text("body")
                await browser.close()
                return text[:5000]
        except ImportError:
            pass
        except Exception as e:
            return f"Could not fetch {url}: {e}"

        return f"Could not fetch {url}"

    # ── Summarize ────────────────────────────────────────────────────────────

    async def _summarize(self, text: str, context: str = "") -> str:
        if not text.strip():
            return "Nothing to summarize"

        prompt = f"""Summarize the following content in 4-5 clear bullet points.
Be factual, concise, and useful. Context: {context}

Content:
{text[:3000]}

Return bullet points only, no preamble."""

        try:
            return await self.router.complete(
                task_type="web_summary",
                prompt=prompt,
                max_tokens=600,
            )
        except Exception as e:
            return f"Summary failed: {e}\n\nRaw result:\n{text[:500]}"

    # ── Open browser ─────────────────────────────────────────────────────────

    def _open_browser(self, url: str) -> str:
        if not url:
            return "No URL provided"
        if not url.startswith("http"):
            url = "https://" + url
        try:
            webbrowser.open(url)
            return f"✓ Opened {url} in default browser"
        except Exception as e:
            return f"✗ Could not open browser: {e}"
