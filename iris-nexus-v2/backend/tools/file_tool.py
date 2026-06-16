"""
IRIS NEXUS 2.0 — FileTool
Full file system operations: read, write, move, delete, rename, list, search, organize.
Safe by default — destructive ops store undo data for rollback.
"""

import os
import shutil
import glob
import json
from pathlib import Path
from typing import Any

from tools.registry import BaseTool

# Expandable shortcuts IRIS understands
PATH_ALIASES: dict[str, str] = {
    "desktop":   str(Path.home() / "Desktop"),
    "downloads": str(Path.home() / "Downloads"),
    "documents": str(Path.home() / "Documents"),
    "pictures":  str(Path.home() / "Pictures"),
    "music":     str(Path.home() / "Music"),
    "videos":    str(Path.home() / "Videos"),
    "home":      str(Path.home()),
    "temp":      os.environ.get("TEMP", "/tmp"),
}

# Extensions grouped by type (for organize action)
TYPE_MAP: dict[str, list[str]] = {
    "Images":     [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".ico"],
    "Videos":     [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"],
    "Audio":      [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"],
    "Documents":  [".pdf", ".docx", ".doc", ".txt", ".odt", ".rtf", ".md"],
    "Spreadsheets": [".xlsx", ".xls", ".csv", ".ods"],
    "Code":       [".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json",
                   ".yaml", ".yml", ".toml", ".sh", ".bat", ".ps1", ".cpp", ".c", ".h"],
    "Archives":   [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"],
    "Executables":[".exe", ".msi", ".dmg", ".deb", ".rpm"],
}


class FileTool(BaseTool):
    name = "file_ops"
    description = "Read, write, move, delete, rename, list, search, and organize files"
    actions = ["read", "write", "append", "move", "copy", "delete",
               "rename", "list", "search", "organize", "exists", "mkdir"]

    def __init__(self):
        self._undo_stack: list[dict] = []  # for rollback

    async def execute(self, params: dict[str, Any]) -> str:
        action = params.get("action", "")
        path   = self._resolve(params.get("path", ""))

        if action == "read":
            return self._read(path, params.get("lines", 0))
        elif action == "write":
            return self._write(path, params.get("content", ""), overwrite=params.get("overwrite", True))
        elif action == "append":
            return self._append(path, params.get("content", ""))
        elif action == "move":
            return self._move(path, self._resolve(params.get("dest", "")))
        elif action == "copy":
            return self._copy(path, self._resolve(params.get("dest", "")))
        elif action == "delete":
            return self._delete(path)
        elif action == "rename":
            return self._rename(path, params.get("new_name", ""))
        elif action == "list":
            return self._list(path, params.get("pattern", "*"), params.get("recursive", False))
        elif action == "search":
            return self._search(path, params.get("query", ""), params.get("extension", ""))
        elif action == "organize":
            return self._organize(path)
        elif action == "exists":
            return str(Path(path).exists())
        elif action == "mkdir":
            return self._mkdir(path)
        return f"Unknown action: {action}"

    async def rollback(self):
        """Undo the last destructive operation."""
        if not self._undo_stack:
            return
        op = self._undo_stack.pop()
        try:
            if op["type"] == "delete":
                # Restore from backup
                shutil.copy2(op["backup"], op["original"])
                os.remove(op["backup"])
            elif op["type"] == "move":
                shutil.move(op["dest"], op["src"])
            elif op["type"] == "write" and op.get("had_original"):
                shutil.copy2(op["backup"], op["path"])
                os.remove(op["backup"])
            elif op["type"] == "write":
                os.remove(op["path"])
        except Exception as e:
            print(f"Rollback error: {e}")

    # ── Actions ──────────────────────────────────────────────────────────────

    def _read(self, path: str, lines: int = 0) -> str:
        p = Path(path)
        if not p.exists():
            return f"File not found: {path}"
        if p.stat().st_size > 5 * 1024 * 1024:
            return f"File too large to read ({p.stat().st_size // 1024}KB). Use search instead."
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
            if lines:
                text = "\n".join(text.splitlines()[:lines])
            return text[:8000] if len(text) > 8000 else text
        except Exception as e:
            return f"Read error: {e}"

    def _write(self, path: str, content: str, overwrite: bool = True) -> str:
        p = Path(path)
        had_original = p.exists()
        backup = None
        if had_original:
            backup = str(p) + ".iris_bak"
            shutil.copy2(p, backup)
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            self._undo_stack.append({
                "type": "write", "path": str(p),
                "had_original": had_original, "backup": backup
            })
            return f"✓ Written {len(content)} chars to {path}"
        except Exception as e:
            if backup and Path(backup).exists():
                shutil.copy2(backup, p)
                os.remove(backup)
            return f"Write error: {e}"

    def _append(self, path: str, content: str) -> str:
        p = Path(path)
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "a", encoding="utf-8") as f:
                f.write(content)
            return f"✓ Appended {len(content)} chars to {path}"
        except Exception as e:
            return f"Append error: {e}"

    def _move(self, src: str, dest: str) -> str:
        if not src or not dest:
            return "Move requires both path and dest"
        try:
            shutil.move(src, dest)
            self._undo_stack.append({"type": "move", "src": src, "dest": dest})
            return f"✓ Moved {src} → {dest}"
        except Exception as e:
            return f"Move error: {e}"

    def _copy(self, src: str, dest: str) -> str:
        if not src or not dest:
            return "Copy requires both path and dest"
        try:
            if Path(src).is_dir():
                shutil.copytree(src, dest)
            else:
                shutil.copy2(src, dest)
            return f"✓ Copied {src} → {dest}"
        except Exception as e:
            return f"Copy error: {e}"

    def _delete(self, path: str) -> str:
        p = Path(path)
        if not p.exists():
            return f"Not found: {path}"
        backup = str(p) + ".iris_bak"
        try:
            shutil.copy2(p, backup) if p.is_file() else None
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            self._undo_stack.append({
                "type": "delete", "original": str(p), "backup": backup
            })
            return f"✓ Deleted {path}"
        except Exception as e:
            return f"Delete error: {e}"

    def _rename(self, path: str, new_name: str) -> str:
        p = Path(path)
        if not p.exists():
            return f"Not found: {path}"
        new_path = p.parent / new_name
        try:
            p.rename(new_path)
            self._undo_stack.append({"type": "move", "src": str(new_path), "dest": str(p)})
            return f"✓ Renamed to {new_name}"
        except Exception as e:
            return f"Rename error: {e}"

    def _list(self, path: str, pattern: str = "*", recursive: bool = False) -> str:
        p = Path(path)
        if not p.exists():
            return f"Directory not found: {path}"
        try:
            if recursive:
                items = list(p.rglob(pattern))[:100]
            else:
                items = list(p.glob(pattern))[:50]
            if not items:
                return f"No files matching '{pattern}' in {path}"
            lines = []
            for item in sorted(items):
                size = f"{item.stat().st_size:,}B" if item.is_file() else "DIR"
                lines.append(f"  {'📁' if item.is_dir() else '📄'} {item.name} ({size})")
            return f"Contents of {path}:\n" + "\n".join(lines)
        except Exception as e:
            return f"List error: {e}"

    def _search(self, path: str, query: str, extension: str = "") -> str:
        if not query:
            return "Search query required"
        p = Path(path) if path else Path.home()
        if not p.exists():
            p = Path.home()
        results = []
        pattern = f"**/*{extension}" if extension else "**/*"
        try:
            for item in p.rglob(pattern if extension else "*"):
                if len(results) >= 20:
                    break
                if item.is_file() and query.lower() in item.name.lower():
                    results.append(str(item))
        except PermissionError:
            pass
        if not results:
            return f"No files matching '{query}' found in {p}"
        return f"Found {len(results)} file(s):\n" + "\n".join(f"  {r}" for r in results)

    def _organize(self, path: str) -> str:
        """Sort files in a folder into type-named subfolders."""
        p = Path(path)
        if not p.exists() or not p.is_dir():
            return f"Not a valid directory: {path}"
        moved = 0
        skipped = 0
        for item in p.iterdir():
            if item.is_dir():
                continue
            ext = item.suffix.lower()
            target_folder = "Other"
            for folder, exts in TYPE_MAP.items():
                if ext in exts:
                    target_folder = folder
                    break
            dest_dir = p / target_folder
            dest_dir.mkdir(exist_ok=True)
            dest = dest_dir / item.name
            if dest.exists():
                skipped += 1
                continue
            shutil.move(str(item), str(dest))
            moved += 1
        return f"✓ Organized {path}: {moved} files moved, {skipped} skipped (already existed)"

    def _mkdir(self, path: str) -> str:
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
            return f"✓ Created directory: {path}"
        except Exception as e:
            return f"mkdir error: {e}"

    # ── Helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _resolve(path: str) -> str:
        """Expand aliases and env vars in a path."""
        if not path:
            return ""
        lower = path.lower().strip()
        for alias, real in PATH_ALIASES.items():
            if lower == alias or lower.startswith(alias + "/") or lower.startswith(alias + "\\"):
                path = real + path[len(alias):]
                break
        return str(Path(os.path.expandvars(os.path.expanduser(path))))
