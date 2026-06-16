"""
IRIS NEXUS 2.0 — TermTool
Execute terminal commands and scripts safely.
- Blocks dangerous destructive commands by default
- Captures stdout + stderr
- 30s timeout enforced
- run_script writes a temp file and executes it
"""

import asyncio
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from tools.registry import BaseTool

# Commands that are always blocked regardless of context
BLOCKED_COMMANDS = {
    "format", "mkfs", "fdisk", "dd", "rm -rf /",
    "rmdir /s /q c:\\", "del /f /s /q c:\\",
    "shutdown", "halt", "reboot", ":(){ :|:& };:",  # fork bomb
}

# Working directory default
DEFAULT_CWD = str(Path.home())


class TermTool(BaseTool):
    name = "terminal"
    description = "Run shell commands and scripts on the local machine"
    actions = ["run_command", "run_script", "run_python", "get_env", "set_cwd"]

    def __init__(self):
        self._cwd = DEFAULT_CWD
        self._last_command: str | None = None

    async def execute(self, params: dict[str, Any]) -> str:
        action = params.get("action", "")

        if action == "run_command":
            return await self._run(params.get("command", ""))
        elif action == "run_script":
            return await self._run_script(
                params.get("script", ""),
                params.get("lang", "bat"),
            )
        elif action == "run_python":
            return await self._run_python(params.get("code", ""))
        elif action == "get_env":
            return self._get_env(params.get("key", ""))
        elif action == "set_cwd":
            return self._set_cwd(params.get("path", ""))
        return f"Unknown action: {action}"

    async def rollback(self):
        # Terminal commands can't be auto-rolled back — log only
        if self._last_command:
            print(f"[TermTool] Cannot auto-rollback: {self._last_command}")

    # ── Run command ──────────────────────────────────────────────────────────

    async def _run(self, command: str) -> str:
        if not command.strip():
            return "No command provided"

        # Safety check
        blocked = self._is_blocked(command)
        if blocked:
            return f"✗ Blocked: '{blocked}' is a dangerous command and cannot be executed."

        self._last_command = command

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self._cwd,
                env=os.environ.copy(),
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)
            except asyncio.TimeoutError:
                proc.kill()
                return f"✗ Command timed out after 30s: {command}"

            out = stdout.decode("utf-8", errors="replace").strip()
            err = stderr.decode("utf-8", errors="replace").strip()

            if proc.returncode == 0:
                return out[:3000] if out else "✓ Command completed (no output)"
            else:
                return f"✗ Exit code {proc.returncode}\n{err or out}"[:3000]

        except Exception as e:
            return f"✗ Execution error: {e}"

    # ── Run script ───────────────────────────────────────────────────────────

    async def _run_script(self, script: str, lang: str = "bat") -> str:
        if not script.strip():
            return "No script content provided"

        suffix_map = {"bat": ".bat", "ps1": ".ps1", "sh": ".sh", "python": ".py", "py": ".py"}
        suffix = suffix_map.get(lang.lower(), ".bat")

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=suffix, delete=False,
            encoding="utf-8", dir=self._cwd
        ) as f:
            f.write(script)
            tmp_path = f.name

        try:
            if suffix == ".ps1":
                cmd = f'powershell -ExecutionPolicy Bypass -File "{tmp_path}"'
            elif suffix in (".py",):
                cmd = f'python "{tmp_path}"'
            elif suffix == ".sh":
                cmd = f'bash "{tmp_path}"'
            else:
                cmd = f'"{tmp_path}"'

            result = await self._run(cmd)
            return result
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass

    # ── Run Python inline ────────────────────────────────────────────────────

    async def _run_python(self, code: str) -> str:
        """Execute Python code inline and capture output."""
        if not code.strip():
            return "No code provided"

        # Wrap in try/except and print capture
        wrapped = f"""
import sys, io
_out = io.StringIO()
sys.stdout = _out
sys.stderr = _out
try:
{chr(10).join('    ' + line for line in code.splitlines())}
except Exception as _e:
    print(f"Error: {{_e}}")
finally:
    sys.stdout = sys.__stdout__
    sys.stderr = sys.__stderr__
print(_out.getvalue(), end='')
"""
        return await self._run_script(wrapped, lang="py")

    # ── Env / cwd ────────────────────────────────────────────────────────────

    def _get_env(self, key: str) -> str:
        if key:
            return os.environ.get(key, f"Env var '{key}' not set")
        # Return a safe subset of env vars
        safe_keys = ["PATH", "USERNAME", "COMPUTERNAME", "OS", "TEMP", "USERPROFILE"]
        return "\n".join(f"{k}={os.environ.get(k, '')}" for k in safe_keys)

    def _set_cwd(self, path: str) -> str:
        p = Path(os.path.expandvars(os.path.expanduser(path)))
        if p.exists() and p.is_dir():
            self._cwd = str(p)
            return f"✓ Working directory set to {self._cwd}"
        return f"✗ Directory not found: {path}"

    # ── Safety ───────────────────────────────────────────────────────────────

    @staticmethod
    def _is_blocked(command: str) -> str | None:
        cmd_lower = command.lower().strip()
        for blocked in BLOCKED_COMMANDS:
            if blocked in cmd_lower:
                return blocked
        return None
