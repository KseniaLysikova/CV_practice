from pathlib import Path

PHONE_CLASS_ID = 67
PHONE_CLASS_NAME = "cell phone"

DATA_DIR = Path("data")
HISTORY_DIR = DATA_DIR / "history"
DB_PATH = DATA_DIR / "detections.db"


def ensure_dirs() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    HISTORY_DIR.mkdir(exist_ok=True)
