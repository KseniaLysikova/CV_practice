import sqlite3

from app.core.config import DB_PATH, ensure_dirs


def init_db():
    ensure_dirs()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS detections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            file_type TEXT NOT NULL,
            file_name TEXT,
            total_phones INTEGER NOT NULL,
            detections_json TEXT NOT NULL,
            has_violation BOOLEAN NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()
