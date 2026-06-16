"""
IRIS NEXUS 2.0 — Tool Registry
Central registry: all tools register here. Executor calls registry.run(tool, params).
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseTool(ABC):
    name: str = ""
    description: str = ""
    actions: list[str] = []

    @abstractmethod
    async def execute(self, params: dict[str, Any]) -> str: ...

    async def rollback(self) -> None:
        pass  # override in tools that support undo


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool
        print(f"  [*] Registered tool: {tool.name}")

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def all_descriptions(self) -> list[dict]:
        return [
            {"name": t.name, "description": t.description, "actions": t.actions}
            for t in self._tools.values()
        ]

    async def run(self, tool_name: str, params: dict[str, Any]) -> str:
        tool = self._tools.get(tool_name)
        if not tool:
            available = ", ".join(self._tools) or "none loaded"
            return f"Unknown tool '{tool_name}'. Available: {available}"
        try:
            return await tool.execute(params)
        except Exception as e:
            return f"Tool '{tool_name}' crashed: {e}"


# ── singleton ──────────────────────────────────────────────────────────────────
registry = ToolRegistry()

def _load_tools():
    from tools.app_tool  import AppTool
    from tools.file_tool import FileTool
    from tools.term_tool import TermTool
    from tools.clip_tool import ClipTool
    from tools.web_tool  import WebTool
    from tools.system_tool import SystemTool

    for tool in [AppTool(), FileTool(), TermTool(), ClipTool(), WebTool(), SystemTool()]:
        registry.register(tool)

_load_tools()
