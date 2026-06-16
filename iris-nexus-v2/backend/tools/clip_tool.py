"""
IRIS NEXUS 2.0 — ClipTool
Read from and write to the Windows clipboard.
Uses pyperclip (cross-platform) with win32clipboard fallback.
"""

from typing import Any
from tools.registry import BaseTool


class ClipTool(BaseTool):
    name = "clipboard"
    description = "Read from and write to the system clipboard"
    actions = ["read", "write", "clear", "append"]

    def __init__(self):
        self._last_content: str = ""   # for rollback

    async def execute(self, params: dict[str, Any]) -> str:
        action = params.get("action", "")

        if action == "read":
            return self._read()
        elif action == "write":
            return self._write(params.get("text", ""))
        elif action == "clear":
            return self._write("")
        elif action == "append":
            current = self._read()
            if current.startswith("✗"):
                current = ""
            return self._write(current + params.get("text", ""))
        return f"Unknown action: {action}"

    async def rollback(self):
        if self._last_content:
            self._write(self._last_content)

    def _read(self) -> str:
        # Try pyperclip first (works everywhere)
        try:
            import pyperclip
            text = pyperclip.paste()
            return text if text else "(clipboard is empty)"
        except Exception:
            pass

        # Fallback: win32clipboard
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            try:
                text = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            except Exception:
                text = ""
            finally:
                win32clipboard.CloseClipboard()
            return text if text else "(clipboard is empty)"
        except Exception as e:
            return f"✗ Cannot read clipboard: {e}. Install pyperclip: pip install pyperclip"

    def _write(self, text: str) -> str:
        # Save current for rollback
        current = self._read()
        if not current.startswith("✗"):
            self._last_content = current

        try:
            import pyperclip
            pyperclip.copy(text)
            return f"✓ Clipboard updated ({len(text)} chars)"
        except Exception:
            pass

        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, text)
            win32clipboard.CloseClipboard()
            return f"✓ Clipboard updated ({len(text)} chars)"
        except Exception as e:
            return f"✗ Cannot write clipboard: {e}. Install pyperclip: pip install pyperclip"
