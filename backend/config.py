"""
Application configuration — loads environment variables and provides
typed settings for the rest of the backend.
"""

import os
from datetime import time
from pathlib import Path

from dotenv import load_dotenv

# Resolve paths relative to the backend directory
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


# ── Database ──────────────────────────────────────────────────
DB_TYPE: str = os.getenv("DB_TYPE", "mysql")
DB_HOST: str = os.getenv("DB_HOST", "localhost")
DB_PORT: str = os.getenv("DB_PORT", "5432")
DB_NAME: str = os.getenv("DB_NAME", "face_attendance")
DB_USER: str = os.getenv("DB_USER", "admin")
DB_PASSWORD: str = os.getenv("DB_PASSWORD", "yourpassword")


def database_url() -> str:
    """Build a SQLAlchemy-compatible database URL from env vars."""
    if DB_TYPE == "mysql":
        return f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


# ── School schedule ───────────────────────────────────────────
def _parse_time(val: str) -> time:
    h, m = val.split(":")
    return time(int(h), int(m))


SCHOOL_START_TIME: time = _parse_time(os.getenv("SCHOOL_START_TIME", "08:30"))
LATE_THRESHOLD: time = _parse_time(os.getenv("LATE_THRESHOLD", "09:00"))
EARLY_LEAVE_THRESHOLD: time = _parse_time(os.getenv("EARLY_LEAVE_THRESHOLD", "15:00"))

# ── Camera / Face recognition ─────────────────────────────────
CAMERA_INDEX: int = int(os.getenv("CAMERA_INDEX", "0"))
# Down‑scale resolution for faster processing (width × height)
FRAME_WIDTH: int = int(os.getenv("FRAME_WIDTH", "640"))
FRAME_HEIGHT: int = int(os.getenv("FRAME_HEIGHT", "480"))

# Face match threshold – higher = more tolerant (default raised from 0.5 to 0.6)
FACE_MATCH_THRESHOLD: float = float(os.getenv("FACE_MATCH_THRESHOLD", "0.6"))
LIVENESS_THRESHOLD: float = float(os.getenv("LIVENESS_THRESHOLD", "0.85"))
# Process every Nth frame (higher value reduces CPU load)
PROCESS_EVERY_N_FRAMES: int = int(os.getenv("PROCESS_EVERY_N_FRAMES", "5"))

# ── Snapshot directories ──────────────────────────────────────
SNAPSHOT_DIR: Path = BASE_DIR / Path(os.getenv("SNAPSHOT_DIR", "./snapshots"))
SPOOF_SNAPSHOT_DIR: Path = BASE_DIR / Path(os.getenv("SPOOF_SNAPSHOT_DIR", "./snapshots/spoofs"))

# Ensure directories exist
SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
SPOOF_SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
