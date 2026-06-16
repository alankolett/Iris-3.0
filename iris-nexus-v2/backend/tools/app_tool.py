"""
IRIS NEXUS 2.0 — AppTool
Controls Windows applications: open, close, focus, list.
Uses subprocess for launching and pywin32 for window management.
"""

import subprocess
import time
from typing import Any

from tools.registry import BaseTool

# ─── Known app paths ─────────────────────────────────────────────────────────
# Add more as needed. Keys are lowercase aliases IRIS will recognise.

APP_MAP: dict[str, str | list[str]] = {
    "notepad":       "notepad.exe",
    "vs code":       ["code", "code.exe"],
    "vscode":        ["code", "code.exe"],
    "code":          ["code", "code.exe"],
    "chrome":        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "edge":          "msedge.exe",
    "microsoft edge":"msedge.exe",
    "firefox":       r"C:\Program Files\Mozilla Firefox\firefox.exe",
    "explorer":      "explorer.exe",
    "calculator":    "calc.exe",
    "terminal":      ["wt.exe", "cmd.exe"],
    "cmd":           "cmd.exe",
    "powershell":    "powershell.exe",
    "task manager":  "taskmgr.exe",
    "paint":         "mspaint.exe",
    "word":          r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
    "excel":         r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
    "spotify":       [r"%APPDATA%\Spotify\Spotify.exe", "spotify"],
    "discord":       [r"%LOCALAPPDATA%\Discord\app-*\Discord.exe", "discord"],
    "steam":         r"C:\Program Files (x86)\Steam\steam.exe",
    "cursor":        ["cursor", "cursor.exe"],
    "slack":         [r"%LOCALAPPDATA%\slack\slack.exe", "slack"],
    "notion":        [r"%LOCALAPPDATA%\Programs\Notion\Notion.exe", "notion"],
    "ollama":        [r"%LOCALAPPDATA%\Programs\Ollama\ollama app.exe", "ollama"],
    "vmware":        [r"C:\Program Files (x86)\VMware\VMware Workstation\vmware.exe", "vmware"],
}


class AppTool(BaseTool):
    name        = "app_control"
    description = "Open, close, focus, and list running applications on Windows"
    actions     = ["open", "close", "focus", "list_running", "is_running"]

    def __init__(self):
        self._last_launched: str | None = None   # for rollback (close what we opened)

    async def execute(self, params: dict[str, Any]) -> str:
        action   = params.get("action", "")
        app_name = (params.get("app") or params.get("app_name", "")).lower().strip()

        if action == "open":
            return await self._open(app_name, params.get("args", ""))
        elif action == "close":
            return await self._close(app_name)
        elif action == "focus":
            return self._focus(app_name)
        elif action == "list_running":
            return self._list_running()
        elif action == "is_running":
            return str(self._is_running(app_name))
        else:
            return f"Unknown action: {action}"

    async def rollback(self):
        """Close whatever we last opened."""
        if self._last_launched:
            await self._close(self._last_launched)
            self._last_launched = None

    # ── Open ─────────────────────────────────────────────────────────────────

    async def _open(self, app_name: str, extra_args: str = "") -> str:
        exe = self._resolve(app_name)
        if not exe:
            return f"App '{app_name}' not found. Add it to APP_MAP or try the full path."

        cmd = f"{exe} {extra_args}".strip()
        try:
            subprocess.Popen(cmd, shell=True)
            self._last_launched = app_name

            # Wait up to 6s for window to appear
            for _ in range(12):
                time.sleep(0.5)
                if self._is_running(app_name):
                    return f"✓ {app_name.title()} opened successfully"
            return f"✓ {app_name.title()} launched (window may still be loading)"
        except Exception as e:
            return f"✗ Failed to open {app_name}: {e}"

    # ── Close ────────────────────────────────────────────────────────────────

    async def _close(self, app_name: str) -> str:
        process_name = self._to_process_name(app_name)
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", process_name],
                capture_output=True, text=True
            )
            return f"✓ {app_name.title()} closed"
        except Exception as e:
            return f"✗ Could not close {app_name}: {e}"

    # ── Focus ────────────────────────────────────────────────────────────────

    def _focus(self, app_name: str) -> str:
        try:
            import win32gui, win32con
            target = app_name.lower()

            def enum_handler(hwnd, _):
                title = win32gui.GetWindowText(hwnd).lower()
                if target in title and win32gui.IsWindowVisible(hwnd):
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                    win32gui.SetForegroundWindow(hwnd)

            win32gui.EnumWindows(enum_handler, None)
            return f"✓ Focused {app_name.title()}"
        except ImportError:
            return "pywin32 not installed — focus not available"
        except Exception as e:
            return f"✗ Focus failed: {e}"

    # ── List running ─────────────────────────────────────────────────────────

    def _list_running(self) -> str:
        try:
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True, text=True
            )
            lines = result.stdout.strip().split("\n")[:20]
            apps  = [line.split(",")[0].strip('"') for line in lines if line]
            return f"Running: {', '.join(apps[:15])}"
        except Exception as e:
            return f"Could not list processes: {e}"

    def _is_running(self, app_name: str) -> bool:
        process_name = self._to_process_name(app_name)
        try:
            result = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {process_name}", "/NH"],
                capture_output=True, text=True
            )
            return process_name.lower() in result.stdout.lower()
        except Exception:
            return False

    # ── Helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _resolve(app_name: str) -> str | None:
        """Get the executable for an app name."""
        if not app_name:
            return None

        candidates = APP_MAP.get(app_name)
        if not candidates:
            # Try partial match
            for key in APP_MAP:
                if key in app_name or app_name in key:
                    candidates = APP_MAP[key]
                    break
        if not candidates:
            # Last resort: try running it directly
            return app_name
        if isinstance(candidates, list):
            return candidates[0]
        return candidates

    @staticmethod
    def _to_process_name(app_name: str) -> str:
        """Convert friendly name to process name for tasklist/taskkill."""
        mapping = {
            "vs code": "Code.exe",
            "vscode": "Code.exe",
            "code": "Code.exe",
            "chrome": "chrome.exe",
            "firefox": "firefox.exe",
            "edge": "msedge.exe",
            "microsoft edge": "msedge.exe",
            "notepad": "notepad.exe",
            "calculator": "Calculator.exe",
            "terminal": "WindowsTerminal.exe",
            "notion": "Notion.exe",
            "spotify": "Spotify.exe",
            "ollama": "ollama app.exe",
            "vmware": "vmware.exe",
        }
        return mapping.get(app_name.lower(), f"{app_name}.exe")
