import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Database
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:88888888@localhost:5432/top-health-chatbot",
)

# Intents directory
INTENTS_DIR = BASE_DIR / "intents"

# Session timeout (seconds)
SESSION_TIMEOUT = int(os.getenv("SESSION_TIMEOUT", "600"))
