
import json
from datetime import datetime, timedelta
from pathlib import Path

from path_helpers import APP_INTERNAL_DIR

SESSION_FILE = Path(APP_INTERNAL_DIR) / "session.json"

MAX_SESSION_AGE = timedelta(days=30)
MAX_INACTIVE_TIME = timedelta(days=7)


def load_session():
    if not SESSION_FILE.exists():
        return None

    try:
        with open(SESSION_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return None


def save_session():
    now = datetime.now().isoformat()

    data = {
        "login_time": now,
        "last_used": now
    }

    with open(SESSION_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def update_last_used():
    session = load_session()

    if session is None:
        return

    session["last_used"] = datetime.now().isoformat()

    with open(SESSION_FILE, "w", encoding="utf-8") as file:
        json.dump(session, file, ensure_ascii=False, indent=4)


def is_session_expired():
    session = load_session()

    if session is None:
        return True

    try:
        login_time = datetime.fromisoformat(session["login_time"])
        last_used = datetime.fromisoformat(session["last_used"])
    except (KeyError, ValueError, TypeError):
        return True

    now = datetime.now()

    if now - login_time >= MAX_SESSION_AGE:
        return True

    if now - last_used >= MAX_INACTIVE_TIME:
        return True

    return False
