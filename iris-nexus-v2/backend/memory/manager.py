"""
IRIS NEXUS 2.0 — Memory Manager
Dual-layer memory system:
  - SQLite  → structured storage (conversation turns, facts, audit log)
  - ChromaDB → semantic vector search for NLP recall ("what did I say about X?")

No speech. No fluff. Pure recall.
"""

import json
import os
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

# ChromaDB is optional — falls back gracefully if not installed
try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    print("⚠️  ChromaDB not installed. Semantic recall disabled. Run: pip install chromadb")

# Gemini embeddings via provider_router (lazy import to avoid circular)
EMBED_AVAILABLE = bool(os.getenv("GEMINI_API_KEY", ""))

DATA_DIR = Path("data")
DB_PATH  = DATA_DIR / "iris_memory.db"
CHROMA_PATH = str(DATA_DIR / "chroma")

# ─── Memory Manager ──────────────────────────────────────────────────────────

class MemoryManager:
    """
    Public API used by executor and planner:
      await memory.init()
      await memory.recall(text)          → list[str]  (relevant context snippets)
      await memory.store(text, category) → str         (memory id)
      await memory.maybe_store(...)      → None        (auto-store if worth it)
      memory.add_turn(session, role, text)
      memory.list_memories(category, limit) → list[dict]
      memory.delete_memory(mem_id)
      memory.clear_all()
    """

    def __init__(self):
        self._db: sqlite3.Connection | None = None
        self._chroma_col = None   # ChromaDB collection
        self._router = None       # ProviderRouter for embeddings

    # ── Init ─────────────────────────────────────────────────────────────────

    async def init(self):
        DATA_DIR.mkdir(exist_ok=True)
        self._init_sqlite()
        self._init_chroma()
        print("🧠 MemoryManager ready")

    def _init_sqlite(self):
        self._db = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        cur = self._db.cursor()

        # Conversation turns
        cur.execute("""
            CREATE TABLE IF NOT EXISTS turns (
                id        TEXT PRIMARY KEY,
                session   TEXT NOT NULL,
                role      TEXT NOT NULL,
                content   TEXT NOT NULL,
                ts        REAL NOT NULL
            )
        """)

        # Long-term memories (facts, preferences, audit events)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id        TEXT PRIMARY KEY,
                text      TEXT NOT NULL,
                category  TEXT NOT NULL DEFAULT 'fact',
                ts        REAL NOT NULL,
                meta      TEXT          -- JSON blob for extra data
            )
        """)

        self._db.commit()
        print(f"📦 SQLite ready at {DB_PATH}")

    def _init_chroma(self):
        if not CHROMA_AVAILABLE:
            return
        try:
            client = chromadb.PersistentClient(
                path=CHROMA_PATH,
                settings=Settings(anonymized_telemetry=False),
            )
            self._chroma_col = client.get_or_create_collection(
                name="iris_memories",
                metadata={"hnsw:space": "cosine"},
            )
            print(f"🔮 ChromaDB ready at {CHROMA_PATH} ({self._chroma_col.count()} items)")
        except Exception as e:
            print(f"⚠️  ChromaDB init failed: {e}. Falling back to SQLite-only.")
            self._chroma_col = None

    # ── Recall ───────────────────────────────────────────────────────────────

    async def recall(self, query: str, top_k: int = 5) -> list[str]:
        """
        Return the most relevant memory snippets for a query.
        Uses ChromaDB semantic search if available, else SQLite keyword fallback.
        """
        if self._chroma_col is not None and EMBED_AVAILABLE:
            return await self._semantic_recall(query, top_k)
        return self._keyword_recall(query, top_k)

    async def _semantic_recall(self, query: str, top_k: int) -> list[str]:
        try:
            router = self._get_router()
            embedding = await router.embed(query)
            results = self._chroma_col.query(
                query_embeddings=[embedding],
                n_results=min(top_k, self._chroma_col.count() or 1),
            )
            docs = results.get("documents", [[]])[0]
            return [d for d in docs if d]
        except Exception as e:
            print(f"⚠️  Semantic recall failed: {e}, falling back to keyword")
            return self._keyword_recall(query, top_k)

    def _keyword_recall(self, query: str, top_k: int) -> list[str]:
        """Simple SQLite LIKE search across memories and recent turns."""
        if not self._db:
            return []
        results = []
        words = [w for w in query.lower().split() if len(w) > 3][:5]

        if not words:
            # Return most recent memories if no useful keywords
            cur = self._db.execute(
                "SELECT text FROM memories ORDER BY ts DESC LIMIT ?", (top_k,)
            )
            return [row["text"] for row in cur.fetchall()]

        for word in words:
            cur = self._db.execute(
                "SELECT text FROM memories WHERE LOWER(text) LIKE ? ORDER BY ts DESC LIMIT 3",
                (f"%{word}%",),
            )
            for row in cur.fetchall():
                if row["text"] not in results:
                    results.append(row["text"])
            if len(results) >= top_k:
                break

        return results[:top_k]

    # ── Store ────────────────────────────────────────────────────────────────

    async def store(
        self,
        text: str,
        category: str = "fact",
        meta: dict | None = None,
    ) -> str:
        """Persist a memory to SQLite + ChromaDB. Returns the memory ID."""
        if not text.strip():
            return ""

        mem_id = str(uuid.uuid4())
        ts = time.time()

        # SQLite
        if self._db:
            self._db.execute(
                "INSERT INTO memories (id, text, category, ts, meta) VALUES (?, ?, ?, ?, ?)",
                (mem_id, text, category, ts, json.dumps(meta or {})),
            )
            self._db.commit()

        # ChromaDB
        if self._chroma_col is not None and EMBED_AVAILABLE:
            try:
                router = self._get_router()
                embedding = await router.embed(text)
                self._chroma_col.add(
                    ids=[mem_id],
                    embeddings=[embedding],
                    documents=[text],
                    metadatas=[{"category": category, "ts": ts}],
                )
            except Exception as e:
                print(f"⚠️  ChromaDB store failed: {e}")

        return mem_id

    async def maybe_store(
        self,
        user_text: str,
        result: str,
        intent: str,
    ):
        """
        Decide if this interaction is worth storing long-term.
        Stores: successful non-trivial commands, facts stated by user.
        Skips:  clarification requests, failed ops, very short inputs.
        """
        if intent in ("clarification", "chat") or len(user_text) < 10:
            return
        if "FAILED" in result.upper() or "ERROR" in result.upper():
            return

        summary = f"[{intent}] User: {user_text[:200]}"
        await self.store(summary, category="interaction")

    # ── Conversation turns ───────────────────────────────────────────────────

    def add_turn(self, session: str, role: str, content: str):
        """Store a conversation turn (not semantically indexed — fast path)."""
        if not self._db:
            return
        self._db.execute(
            "INSERT INTO turns (id, session, role, content, ts) VALUES (?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), session, role, content[:2000], time.time()),
        )
        self._db.commit()

    def get_turns(self, session: str, limit: int = 20) -> list[dict]:
        """Return recent turns for a session (for context injection)."""
        if not self._db:
            return []
        cur = self._db.execute(
            "SELECT role, content, ts FROM turns WHERE session=? ORDER BY ts DESC LIMIT ?",
            (session, limit),
        )
        rows = cur.fetchall()
        return [dict(r) for r in reversed(rows)]

    # ── List / Delete ────────────────────────────────────────────────────────

    def list_memories(
        self,
        category: str | None = None,
        limit: int = 50,
    ) -> list[dict]:
        if not self._db:
            return []
        if category:
            cur = self._db.execute(
                "SELECT * FROM memories WHERE category=? ORDER BY ts DESC LIMIT ?",
                (category, limit),
            )
        else:
            cur = self._db.execute(
                "SELECT * FROM memories ORDER BY ts DESC LIMIT ?", (limit,)
            )
        return [dict(r) for r in cur.fetchall()]

    def delete_memory(self, mem_id: str):
        if self._db:
            self._db.execute("DELETE FROM memories WHERE id=?", (mem_id,))
            self._db.commit()
        if self._chroma_col:
            try:
                self._chroma_col.delete(ids=[mem_id])
            except Exception:
                pass

    def clear_all(self):
        if self._db:
            self._db.execute("DELETE FROM memories")
            self._db.execute("DELETE FROM turns")
            self._db.commit()
        if self._chroma_col:
            try:
                self._chroma_col.delete(where={"category": {"$ne": "__never__"}})
            except Exception:
                pass

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _get_router(self):
        """Lazy-load ProviderRouter to avoid circular imports at module level."""
        if self._router is None:
            from utils.provider_router import ProviderRouter
            self._router = ProviderRouter()
        return self._router
