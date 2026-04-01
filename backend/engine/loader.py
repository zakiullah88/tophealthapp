import json
import logging
from pathlib import Path

from config import INTENTS_DIR

logger = logging.getLogger(__name__)


def load_all_intents() -> tuple[list[dict], dict]:
    """
    Load every JSON file from the intents directory.

    Returns
    -------
    services : list[dict]
        All service intent definitions (appointment, monitoring, …).
    greetings : dict
        The greetings/farewell/thanks intent definition.
    """
    services: list[dict] = []
    greetings: dict = {
        "patterns": [], "responses": ["Hello!"],
        "farewell_patterns": [], "farewell_responses": ["Goodbye!"],
        "thanks_patterns": [], "thanks_responses": ["You're welcome!"],
    }

    intents_path = Path(INTENTS_DIR)
    if not intents_path.exists():
        logger.warning("Intents directory not found: %s", intents_path)
        return services, greetings

    for filepath in sorted(intents_path.glob("*.json")):
        try:
            with open(filepath, "r", encoding="utf-8") as fh:
                data = json.load(fh)

            if data.get("service") == "greetings":
                greetings = data
                logger.info("Loaded greetings from %s", filepath.name)
            else:
                services.append(data)
                logger.info("Loaded service '%s' from %s", data.get("service"), filepath.name)

        except (json.JSONDecodeError, OSError) as exc:
            logger.error("Failed to load %s: %s", filepath, exc)

    logger.info("Loaded %d service(s) + greetings.", len(services))
    return services, greetings
