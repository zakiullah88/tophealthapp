"""
In-memory conversation session management with slot tracking.
Enhanced for WebSocket + concurrent access safety.
"""

from __future__ import annotations

import time
import asyncio
from dataclasses import dataclass, field
from typing import Optional


# ── Session Model ───────────────────────────────────────────────────

@dataclass
class Session:
    session_id: str
    service: Optional[dict] = None
    intent: Optional[dict] = None
    field_index: int = 0
    collected: dict = field(default_factory=dict)
    slots: dict = field(default_factory=dict)
    awaiting_confirm: bool = False
    last_active: float = field(default_factory=time.time)

    # ── Helpers ──

    @property
    def is_active(self) -> bool:
        return self.intent is not None

    @property
    def fields(self) -> list[dict]:
        return self.intent.get("fields", []) if self.intent else []

    @property
    def current_field(self) -> dict | None:
        while self.field_index < len(self.fields):
            field = self.fields[self.field_index]

            if self.slots.get(field["name"]) is None:
                return field

            self.field_index += 1

        return None

    def reset(self):
        self.service = None
        self.intent = None
        self.field_index = 0
        self.collected = {}
        self.slots = {}
        self.awaiting_confirm = False
        self.last_active = time.time()

    # ── Slot helpers ──

    def update_slot(self, slot_name: str, value):
        self.slots[slot_name] = value
        self.collected[slot_name] = value

    def get_missing_slots(self) -> list[str]:
        if not self.intent:
            return []

        return [
            f["name"] for f in self.fields
            if self.slots.get(f["name"]) is None
        ]


# ── Session Manager ─────────────────────────────────────────────────

class SessionManager:
    """
    Async-safe in-memory session store with expiry.
    Designed for WebSocket + REST hybrid usage.
    """

    def __init__(self, timeout: int = 600):
        self._sessions: dict[str, Session] = {}
        self._timeout = timeout
        self._lock = asyncio.Lock()

    # ── Core API ──

    async def get(self, session_id: str) -> Session:
        async with self._lock:
            self._purge_expired()

            if session_id not in self._sessions:
                self._sessions[session_id] = Session(session_id=session_id)

            session = self._sessions[session_id]
            session.last_active = time.time()
            return session

    async def create(self) -> Session:
        async with self._lock:
            session_id = self._generate_session_id()
            session = Session(session_id=session_id)
            self._sessions[session_id] = session
            return session

    async def delete(self, session_id: str):
        async with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]

    async def exists(self, session_id: str) -> bool:
        async with self._lock:
            return session_id in self._sessions

    # ── Internal Helpers ──

    def _generate_session_id(self) -> str:
        import uuid
        return str(uuid.uuid4())

    def _purge_expired(self):
        now = time.time()

        expired = [
            sid for sid, s in self._sessions.items()
            if now - s.last_active > self._timeout
        ]

        for sid in expired:
            del self._sessions[sid]

    # ── Debug / Monitoring ──

    async def count(self) -> int:
        async with self._lock:
            return len(self._sessions)

    async def get_all_sessions(self) -> list[str]:
        async with self._lock:
            return list(self._sessions.keys())