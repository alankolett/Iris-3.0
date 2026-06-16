"""
IRIS NEXUS 2.0 — Executor (Phase 5)
State machine with:
  - Real-time STEP_START / STEP_DONE / STEP_FAIL broadcasts
  - Per-step timing telemetry
  - Automatic rollback on failure
  - Memory store after each successful step
"""
import asyncio
import time
from enum import Enum
from typing import Any

from tools.registry import registry
from utils.ws_manager import WebSocketManager
from memory.manager import MemoryManager


class AgentState(str, Enum):
    IDLE      = "IDLE"
    PLANNING  = "PLANNING"
    EXECUTING = "EXECUTING"
    SUCCESS   = "SUCCESS"
    FAILED    = "FAILED"
    ROLLBACK  = "ROLLBACK"


class ExecutorAgent:
    def __init__(self, ws_manager: WebSocketManager, memory: MemoryManager):
        self.ws     = ws_manager
        self.memory = memory
        self.state  = AgentState.IDLE
        self._completed_steps: list[dict] = []   # for rollback

    # ── Public entry point ────────────────────────────────────────────────────

    async def run(self, plan: dict[str, Any]) -> None:
        steps = plan.get("steps", [])
        if not steps:
            await self._broadcast("ERROR", message="Plan has no steps.")
            return

        self.state = AgentState.EXECUTING
        self._completed_steps = []
        start_total = time.monotonic()

        await self._broadcast("STATUS", status="EXECUTING",
                              message=f"Executing {len(steps)} step(s)...")

        for i, step in enumerate(steps):
            tool_name = step.get("tool", "")
            params    = step.get("params", {})
            desc      = step.get("description", f"{tool_name} step")

            # ── broadcast step start ──────────────────────────────────────────
            await self._broadcast("STEP_START",
                                  step_index=i,
                                  total_steps=len(steps),
                                  description=desc,
                                  tool=tool_name)

            step_start = time.monotonic()

            try:
                result = await asyncio.wait_for(
                    registry.run(tool_name, params),
                    timeout=30.0,
                )
                elapsed_ms = int((time.monotonic() - step_start) * 1000)

                # store in memory so IRIS learns
                await self.memory.maybe_store(
                    user_text=desc,
                    result=str(result),
                    intent=plan.get("intent", tool_name),
                )

                self._completed_steps.append({"step": step, "result": result})

                await self._broadcast("STEP_DONE",
                                      step_index=i,
                                      result=str(result),
                                      elapsed_ms=elapsed_ms)

            except asyncio.TimeoutError:
                await self._broadcast("STEP_FAIL",
                                      step_index=i,
                                      error=f"Tool '{tool_name}' timed out after 30s")
                await self._rollback(plan.get("intent", ""))
                return

            except Exception as e:
                await self._broadcast("STEP_FAIL",
                                      step_index=i,
                                      error=str(e))
                await self._rollback(plan.get("intent", ""))
                return

            # small breathing room between steps
            await asyncio.sleep(0.05)

        # ── all steps done ────────────────────────────────────────────────────
        total_ms = int((time.monotonic() - start_total) * 1000)
        self.state = AgentState.SUCCESS

        await self._broadcast("DONE",
                              elapsed_ms=total_ms,
                              steps_completed=len(steps),
                              message=f"All {len(steps)} step(s) completed in {total_ms}ms")

        await self._broadcast("STATUS", status="SUCCESS",
                              message="Task complete.")

    # ── Rollback ──────────────────────────────────────────────────────────────

    async def _rollback(self, intent: str) -> None:
        self.state = AgentState.ROLLBACK
        await self._broadcast("STATUS", status="FAILED",
                              message="Step failed — attempting rollback...")

        rolled = 0
        for item in reversed(self._completed_steps):
            tool_name = item["step"].get("tool", "")
            tool      = registry.get(tool_name)
            if tool and hasattr(tool, "rollback"):
                try:
                    await tool.rollback()
                    rolled += 1
                    await self._broadcast("ROLLBACK",
                                          message=f"Rolled back: {tool_name}")
                except Exception as e:
                    await self._broadcast("ROLLBACK",
                                          message=f"Rollback failed for {tool_name}: {e}")

        self.state = AgentState.FAILED
        msg = f"Execution failed. {rolled} step(s) rolled back." if rolled else "Execution failed."
        await self._broadcast("ERROR", message=msg)

    # ── Helper ────────────────────────────────────────────────────────────────

    async def _broadcast(self, msg_type: str, **kwargs) -> None:
        await self.ws.broadcast({"type": msg_type, **kwargs})
