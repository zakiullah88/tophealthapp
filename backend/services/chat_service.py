# backend/services/chat_service.py

from engine.session import SessionManager
from chatbot.core import ChatBot  # adjust import if needed

session_manager = SessionManager()
chatbot = ChatBot()

async def process_message(session_id: str, message: str) -> str:
    # Get or create session
    session = session_manager.get(session_id)

    # Process message using your existing bot
    reply = chatbot.handle(session, message)

    return reply