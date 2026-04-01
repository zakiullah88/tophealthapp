from __future__ import annotations
import logging
import random

from chatbot.constants import HELP_TEXT, CANCEL_WORDS, CONFIRM_YES, CONFIRM_NO
from chatbot.validators import validate_input
from engine.matcher import match_greeting, match_service_intent
from engine.session import Session, SessionManager
from database import insert_request # updated referral insert
from database.repository.referrals import insert_referral
logger = logging.getLogger(__name__)


class ChatBot:
    """Stateful, session-aware chatbot with referral flow."""

    def __init__(self, services: list[dict], greetings: dict, session_timeout: int = 600):
        self.services = services
        self.greetings = greetings
        self.sessions = SessionManager(timeout=session_timeout)

    async def handle(self, session_id: str, message: str) -> str:
        session = self.sessions.get(session_id)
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

    # ── Intent matching ───────────────────────────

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
            session.collected = {}
            session.awaiting_confirm = False

            if session.current_field is None:
                session.awaiting_confirm = True
                return self._build_confirmation(session)

            return self._ask_current_field(session)

        return "I'm sorry, I didn't quite understand that.\n\n" + HELP_TEXT

    # ── Conversation flow ───────────────────────────

    async def _continue_flow(self, session: Session, text: str) -> str:
        if text.lower() in CANCEL_WORDS:
            session.reset()
            return "Request cancelled. How else can I help you?"

        if session.awaiting_confirm:
            return await self._handle_confirmation(session, text)

        field = session.current_field
        if field is None:
            session.reset()
            return "Something went wrong. Let's start over. How can I help?"

        # Validate if a rule exists
        rule = field.get("validate")
        if rule:
            validated = validate_input(text, rule)
            if isinstance(validated, str) and validated.startswith("Invalid"):
                return validated
            else:
                text = validated

        # Save collected value
        session.collected[field["key"]] = text
        session.field_index += 1

        if session.current_field is not None:
            return self._ask_current_field(session)

        # All fields collected, ask for confirmation
        session.awaiting_confirm = True
        return self._build_confirmation(session)

    def _ask_current_field(self, session: Session) -> str:
        field = session.current_field
        if not field:
            return ""
        return field["question"]

    def _build_confirmation(self, session: Session) -> str:
        template = session.intent.get("confirmation_template", "")
        try:
            return template.format(**session.collected)
        except KeyError:
            # fallback if some fields missing
            details = "\n".join(f"- {k}: {v}" for k, v in session.collected.items())
            return f"Please confirm:\n{details}\n\nDo you confirm? (yes/no)"

    async def _handle_confirmation(self, session: Session, text: str) -> str:
        answer = text.lower().strip()
        if answer in CONFIRM_YES:
            return await self._save_request(session)
        if answer in CONFIRM_NO:
            session.reset()
            return "Request cancelled. How else can I help you?"
        return "Please reply with 'yes' to confirm or 'no' to cancel."

    async def _save_request(self, session: Session) -> str:
        table = session.service.get("table", "")
        data = dict(session.collected)

        # ── Referral flow handled separately ──
        if table == "referrals":
            try:
                request_id = await insert_referral(data)
                success_msg = session.intent.get(
                    "success_message",
                    "Your referral request has been submitted successfully!",
                )
                session.reset()
                return f"{success_msg}\n(Request ID: #{request_id})"
            except Exception as exc:
                logger.exception("Failed to save referral request: %s", exc)
                session.reset()
                return (
                    "Sorry, there was an error submitting your referral. "
                    "Please try again later or contact support."
                )

        # ── Default handling for other tables ──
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