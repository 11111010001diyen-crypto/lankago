import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "")
FIREBASE_API_KEY = os.getenv("FIREBASE_API_KEY", "")
NOMINATIM_USER_AGENT = os.getenv("NOMINATIM_USER_AGENT", "LankaGo/1.0 (place search; contact: admin@lankago.local)")


def require_settings() -> None:
    missing = [name for name, value in {
        "DATABASE_URL": DATABASE_URL,
        "FIREBASE_API_KEY": FIREBASE_API_KEY,
    }.items() if not value]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")
