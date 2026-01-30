import json
import sqlite3
from datetime import datetime

from app.core.config import DB_PATH, HISTORY_DIR, ensure_dirs


def save_detection_history(file_type, filename, detections):
    ensure_dirs()

    timestamp = datetime.now()
    timestamp_str = timestamp.isoformat()

    history_data = {
        "timestamp": timestamp_str,
        "file_type": file_type,
        "file_name": filename,
        "total_phones": len(detections),
        "has_violation": len(detections) > 0,
        "detections": detections,
    }

    json_filename = f"{timestamp.strftime('%Y%m%d_%H%M%S')}_{filename}.json"
    json_path = HISTORY_DIR / json_filename
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(history_data, f, ensure_ascii=False, indent=2)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO detections (timestamp, file_type, file_name, total_phones, detections_json, has_violation)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            timestamp_str,
            file_type,
            filename,
            len(detections),
            json.dumps(detections, ensure_ascii=False),
            len(detections) > 0,
        ),
    )
    conn.commit()
    conn.close()
