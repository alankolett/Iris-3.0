"""
IRIS NEXUS 2.0 — REST API Routes
All HTTP endpoints. WebSocket is handled in main.py.
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()


# ─── Request models ──────────────────────────────────────────────────────────

class CommandRequest(BaseModel):
    text:       str
    session_id: str = "default"

class MemoryStoreRequest(BaseModel):
    text:     str
    category: str = "fact"

class ConfirmRequest(BaseModel):
    plan: dict


# ─── Command (HTTP fallback — WS is preferred) ───────────────────────────────

@router.post("/command")
async def run_command(req: CommandRequest, request: Request):
    memory  = request.app.state.memory
    planner = request.app.state.planner
    executor= request.app.state.executor

    memory.add_turn(req.session_id, "user", req.text)
    ctx  = await memory.recall(req.text)
    plan = await planner.build_plan(req.text, ctx)

    if plan.get("confidence", 0) >= 0.8 and not plan.get("confirm_required"):
        result = await executor.run(plan)
        memory.add_turn(req.session_id, "assistant", str(result))
        return {"plan": plan, "result": result}

    return {"plan": plan, "needs_confirm": True}


@router.post("/confirm")
async def confirm_command(req: ConfirmRequest, request: Request):
    result = await request.app.state.executor.run(req.plan)
    return {"result": result}


# ─── Memory ──────────────────────────────────────────────────────────────────

@router.get("/memory")
async def list_memory(request: Request, category: str | None = None, limit: int = 50):
    return request.app.state.memory.list_memories(category=category, limit=limit)

@router.post("/memory")
async def store_memory(req: MemoryStoreRequest, request: Request):
    mem_id = await request.app.state.memory.store(req.text, category=req.category)
    return {"id": mem_id, "stored": bool(mem_id)}

@router.delete("/memory/{mem_id}")
async def delete_memory(mem_id: str, request: Request):
    request.app.state.memory.delete_memory(mem_id)
    return {"deleted": True}

@router.delete("/memory")
async def clear_memory(request: Request):
    request.app.state.memory.clear_all()
    return {"cleared": True}


# ─── Tools ───────────────────────────────────────────────────────────────────

@router.get("/tools")
async def list_tools(request: Request):
    return request.app.state.executor.registry.list_all()


# ─── Status ──────────────────────────────────────────────────────────────────

@router.get("/status")
async def status(request: Request):
    memory = request.app.state.memory
    mem_count = len(memory.list_memories(limit=1000))
    return {
        "state":        request.app.state.executor.state,
        "memory_count": mem_count,
        "ws_clients":   len(request.app.state.ws_manager._connections),
    }
