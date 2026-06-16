"""
IRIS NEXUS 2.0 — main.py
FastAPI + WebSocket server. Two bugs fixed:
  1. NEED_CONFIRM no longer fires on 0-step failed plans
  2. Executor skips gracefully if plan has no steps
"""
import json, os, sys, io
from contextlib import asynccontextmanager
from typing import Any
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# FIX: Windows terminal emoji crashing (UnicodeEncodeError)
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from agents.planner import PlannerAgent
from agents.executor import ExecutorAgent
from memory.manager import MemoryManager
from api.routes import router
from utils.ws_manager import WebSocketManager

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🟣 IRIS NEXUS 2.0 — starting...")
    app.state.memory   = MemoryManager()
    await app.state.memory.init()
    app.state.ws       = WebSocketManager()
    app.state.planner  = PlannerAgent()
    app.state.executor = ExecutorAgent(ws_manager=app.state.ws, memory=app.state.memory)
    print("✅ All agents initialized")
    yield

app = FastAPI(title="IRIS NEXUS 2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router, prefix="/api")

@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await app.state.ws.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            msg: dict[str, Any] = json.loads(data)

            if msg.get("type") == "command":
                text = msg.get("text", "").strip()
                if not text:
                    continue

                await app.state.ws.broadcast({"type": "STATUS", "status": "PLANNING",
                                              "message": f'Planning: "{text}"'})
                memory_ctx = await app.state.memory.recall(text)
                plan = await app.state.planner.build_plan(text, memory_ctx)
                await app.state.ws.broadcast({"type": "PLAN_READY", "plan": plan})

                steps = plan.get("steps", [])

                # FIX 1: never confirm or execute an empty plan
                if not steps:
                    await app.state.ws.broadcast({
                        "type": "ERROR",
                        "message": plan.get("reasoning",
                                            "Couldn't understand that. Try rephrasing."),
                    })
                    await app.state.ws.broadcast({
                        "type": "STATUS", "status": "IDLE"
                    })
                    continue

                if plan.get("confidence", 0) >= 0.8 and not plan.get("confirm_required"):
                    await app.state.executor.run(plan)
                else:
                    await app.state.ws.broadcast({
                        "type": "NEED_CONFIRM", "plan": plan,
                        "message": plan.get("reasoning", "Please confirm this action."),
                    })

            elif msg.get("type") == "confirm":
                plan = msg.get("plan", {})
                # FIX 2: guard here too
                if plan and plan.get("steps"):
                    await app.state.executor.run(plan)
                else:
                    await app.state.ws.broadcast(
                        {"type": "ERROR", "message": "No steps to execute."})
                    await app.state.ws.broadcast(
                        {"type": "STATUS", "status": "IDLE"})

            elif msg.get("type") == "reject":
                await app.state.ws.broadcast(
                    {"type": "STATUS", "status": "IDLE", "message": "Cancelled."})

    except WebSocketDisconnect:
        app.state.ws.disconnect(websocket)

@app.get("/health")
async def health():
    return {"status": "alive", "version": "2.0.0"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
