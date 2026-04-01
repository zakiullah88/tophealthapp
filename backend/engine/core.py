from __future__ import annotations
import logging
import random
import re

from chatbot.constants import HELP_TEXT, CANCEL_WORDS, CONFIRM_YES, CONFIRM_NO
from chatbot.validators import validate_input
from engine.matcher import match_greeting, match_service_intent
from engine.session import Session, SessionManager
from database import insert_request

logger = logging.getLogger(__name__)


class ChatBot:
    """Stateful, session-aware chatbot engine with slot extraction and validation."""

    def __init__(self, services: list[dict], greetings: dict, session_timeout: int = 600):
        self.services = services
        self.greetings = greetings
        self.sessions = SessionManager(timeout=session_timeout)

    # ── ENTRY POINT ──

    async def handle(self, session_id: str, message: str) -> str:
        session = await self.sessions.get(session_id)  # ✅ FIXED

        text = message.strip()
        if not text:
            return "Please type something so I can help you."

        if session.is_active:
            return await self._continue_flow(session, text)

        return await self._match_new_intent(session, text)

    def reload(self, services: list[dict], greetings: dict):
        self.services = services
        self.greetings = greetings
        logger.info("Intents reloaded.")

    # ── Intent matching ──

    async def _match_new_intent(self, session: Session, text: str) -> str:
        greeting_type = match_greeting(text, self.greetings)

        if greeting_type == "greeting":
            return random.choice(self.greetings.get("responses", ["Hello!"]))

        if greeting_type == "farewell":
            return random.choice(self.greetings.get("farewell_responses", ["Goodbye!"]))

        if greeting_type == "thanks":
            return random.choice(self.greetings.get("thanks_responses", ["You're welcome!"]))

        if text.lower() in ("help", "menu", "services", "options"):
            return HELP_TEXT

        match = match_service_intent(text, self.services)

        if match:
            service, intent = match

            session.service = service
            session.intent = intent
            session.field_index = 0
            session.awaiting_confirm = False

            # ── Slot auto-extraction ──
            for field in intent.get("fields", []):
                field_name = field.get("name")
                if not field_name:
                    continue

                if field_name in session.slots:
                    continue

                # Provider extraction (improved)
                if field_name == "provider":
                    m = re.search(r"(?:dr\.?|doctor)\s+([a-zA-Z]+)", text, re.I)
                    if m:
                        session.update_slot("provider", m.group(1).capitalize())

                elif field_name == "date":
                    dt = validate_input(text, "date")
                    if dt and not dt.startswith("Invalid"):
                        session.update_slot("date", dt)

                elif field_name == "time":
                    tm = validate_input(text, "time")
                    if tm and not tm.startswith("Invalid"):
                        session.update_slot("time", tm)

                elif field.get("validate") == "month":
                    month_val = validate_input(text, "month")
                    if month_val and not month_val.startswith("Invalid"):
                        session.update_slot("month", month_val)

            return self._ask_current_field(session)

        return "I'm sorry, I didn't quite understand that.\n\n" + HELP_TEXT

    # ── Conversation flow ──

    async def _continue_flow(self, session: Session, text: str) -> str:

        if text.lower().strip() in CANCEL_WORDS:
            session.reset()
            return "Request cancelled. How else can I help you?"

        if session.awaiting_confirm:
            return await self._handle_confirmation(session, text)

        field = session.current_field

        if not field:
            session.awaiting_confirm = True
            return self._build_confirmation(session)

        # ── Validation ──
        rule = field.get("validate")

        if rule:
            validated = validate_input(text, rule)

            if isinstance(validated, str) and validated.startswith("Invalid"):
                return validated

            text = validated

        # Normalize monitoring type
        if rule == "monitoring_type":
            text = str(text).upper().strip()

        # Store slot
        session.update_slot(field["name"], text)

        if session.current_field is not None:
            return self._ask_current_field(session)

        session.awaiting_confirm = True
        return self._build_confirmation(session)

    # ── Helpers ──

    def _ask_current_field(self, session: Session) -> str:
        field = session.current_field
        if not field:
            return ""
        return field.get("question", "Please provide a value:")

    def _build_confirmation(self, session: Session) -> str:
        template = session.intent.get("confirmation_template", "")

        try:
            return template.format(**session.slots)
        except KeyError:
            details = "\n".join(f"- {k}: {v}" for k, v in session.slots.items())
            return f"Please confirm:\n{details}\n\nDo you confirm? (yes/no)"

    async def _handle_confirmation(self, session: Session, text: str) -> str:
        answer = text.lower().strip().rstrip(".!?,")
        if answer in CONFIRM_YES:
            return await self._save_request(session)

        if answer in CONFIRM_NO:
            session.reset()
            return "Request cancelled. How else can I help you?"

        return "Please reply with 'yes' to confirm or 'no' to cancel."

    async def _save_request(self, session: Session) -> str:
        table = session.service.get("table", "")
        data = dict(session.slots)

        logger.info("Saving request to table: %s with data: %s", table, data)

        if table == "appointments":
            data["status"] = session.intent.get("status", "scheduled")

        try:
            request_id = await insert_request(table, data)

            success_msg = session.intent.get(
                "success_message",
                "Your request has been submitted successfully!",
            )

            session.reset()

            return f"{success_msg}\n(Request ID: #{request_id})"

        except Exception as exc:
            logger.exception("Failed to save request: %s", exc)

            session.reset()

            return (
                "Sorry, there was an error submitting your request. "
                "Please try again later or contact support."
            )