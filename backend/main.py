"""
TOPHEALTH-CHATBOT — FastAPI application entry point.
Chat API + Admin dashboard API + WebSocket support.
"""

from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import SESSION_TIMEOUT
from database import (
    init_pool,
    close_pool,
    init_tables,
    fetch_all,
    fetch_count,
    insert_request
)
from engine.core import ChatBot
from engine.loader import load_all_intents

# ── Logging ─────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
)
logger = logging.getLogger("TOPHEALTH-CHATBOT")

# ── Bot instance ────────────────────────────────────────────────────

bot: ChatBot | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot
    logger.info("Starting TOPHEALTH-CHATBOT…")

    await init_pool()
    await init_tables()

    services, greetings = load_all_intents()
    bot = ChatBot(services, greetings, session_timeout=SESSION_TIMEOUT)

    logger.info("Chatbot ready.")
    yield

    await close_pool()
    logger.info("Shut down.")


# ── App ─────────────────────────────────────────────────────────────

app = FastAPI(title="TOPHEALTH-CHATBOT", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Schemas ─────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    response: str


# ── REST Chat API (unchanged) ───────────────────────────────────────

@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    reply = await bot.handle(session_id, req.message)
    return ChatResponse(session_id=session_id, response=reply)


# ── WebSocket Chat ────────────────────────────────────────────

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await websocket.accept()

    session_id = str(uuid.uuid4())

    # Send session ID to client
    await websocket.send_json({
        "type": "session",
        "session_id": session_id
    })

    try:
        while True:
            data = await websocket.receive_json()

            message = data.get("message")
            client_session = data.get("session_id") or session_id

            if not message:
                await websocket.send_json({
                    "type": "error",
                    "message": "Message cannot be empty"
                })
                continue

            # Typing indicator
            await websocket.send_json({
                "type": "typing",
                "status": True
            })

            try:
                # Call your chatbot
                reply = await bot.handle(client_session, message)

                await websocket.send_json({
                    "type": "message",
                    "reply": reply,
                    "session_id": client_session
                })

            except Exception as e:
                logger.exception("Chatbot error")

                await websocket.send_json({
                    "type": "error",
                    "message": "Internal server error"
                })

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")


# ── Utility APIs ────────────────────────────────────────────────────

@app.post("/api/reload")
async def reload_intents():
    services, greetings = load_all_intents()
    bot.reload(services, greetings)
    return {"status": "ok", "message": "Intents reloaded."}


@app.get("/api/health")
async def health():
    return {"status": "healthy"}


# ── Admin API endpoints ────────────────────────────────────────────

@app.get("/admin/appointments")
async def admin_appointments(status: Optional[str] = Query(None)):
    rows = await fetch_all("appointments", status_filter=status)
    return {"data": _serialize(rows)}


@app.get("/admin/monitoring")
async def admin_monitoring():
    rows = await fetch_all("monitoring_requests")
    return {"data": _serialize(rows)}


@app.get("/admin/lab-orders")
async def admin_lab_orders():
    rows = await fetch_all("lab_orders")
    return {"data": _serialize(rows)}


@app.get("/admin/patient-statements")
async def admin_patient_statements():
    rows = await fetch_all("patient_statements")
    return {"data": _serialize(rows)}


@app.get("/admin/medicine-refills")
async def admin_medicine_refills():
    rows = await fetch_all("medicine_refills")
    return {"data": _serialize(rows)}


@app.get("/admin/referrals")
async def admin_referrals():
    rows = await fetch_all("referrals")
    return {"data": _serialize(rows)}


@app.get("/admin/clinical")
async def admin_clinical():
    rows = await fetch_all("clinical_requests")
    return {"data": _serialize(rows)}


@app.get("/admin/documents")
async def admin_documents():
    rows = await fetch_all("documents_requests")
    return {"data": _serialize(rows)}


@app.get("/admin/counts")
async def admin_counts():
    tables = [
        "appointments", "monitoring_requests", "lab_orders",
        "patient_statements", "medicine_refills", "referrals",
        "clinical_requests", "documents_requests",
    ]
    counts = {}
    for t in tables:
        counts[t] = await fetch_count(t)
    return counts


# ── Helpers ─────────────────────────────────────────────────────────

def _serialize(rows: list[dict]) -> list[dict]:
    """Convert date/time/datetime objects to strings for JSON."""
    import datetime
    out = []
    for row in rows:
        r = {}
        for k, v in row.items():
            if isinstance(v, (datetime.date, datetime.time, datetime.datetime)):
                r[k] = str(v)
            else:
                r[k] = v
        out.append(r)
    return out