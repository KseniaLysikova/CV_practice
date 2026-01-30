import os
import tempfile
from datetime import datetime

from fastapi import APIRouter, FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from app.core.detection import process_image
from app.core.db import init_db
from app.core.reports import generate_excel_report, generate_pdf_report
from app.core.config import DB_PATH, PHONE_CLASS_ID, PHONE_CLASS_NAME
from starlette.background import BackgroundTask
import sqlite3
import json

router = APIRouter()


def create_app():
    app = FastAPI(title="Phone Detection API for Exams", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    init_db()
    app.include_router(router)
    return app


@router.get("/")
async def root():
    return {
        "message": "Phone Detection API работает.",
        "version": "2.0.0"
    }


@router.post("/detect")
async def detect_objects(file: UploadFile = File(...)):
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Файл должен быть изображением"
        )

    image_bytes = await file.read()
    result = process_image(image_bytes, file.filename or "image.jpg")
    return JSONResponse(content=result)


@router.get("/model-info")
async def get_model_info():
    return {
        "model_name": "YOLOv8n",
        "target_class": PHONE_CLASS_NAME,
        "target_class_id": PHONE_CLASS_ID,
        "description": "Детекция использования телефонов на экзаменах"
    }


@router.get("/history")
async def get_history(limit: int = 50):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM detections
        ORDER BY timestamp DESC
        LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()

    history = []
    for row in rows:
        history.append({
            "id": row["id"],
            "timestamp": row["timestamp"],
            "file_type": row["file_type"],
            "file_name": row["file_name"],
            "total_phones": row["total_phones"],
            "has_violation": bool(row["has_violation"]),
            "detections": json.loads(row["detections_json"])
        })

    return {"history": history, "total": len(history)}


@router.get("/statistics")
async def get_statistics():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) FROM detections')
    total_detections = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM detections WHERE has_violation = 1')
    total_violations = cursor.fetchone()[0]

    cursor.execute('SELECT SUM(total_phones) FROM detections')
    total_phones = cursor.fetchone()[0] or 0

    cursor.execute('''
        SELECT date(timestamp) as date,
               COUNT(*) as count,
               SUM(CASE WHEN has_violation = 1 THEN 1 ELSE 0 END) as violations
        FROM detections
        WHERE timestamp >= datetime('now', '-7 days')
        GROUP BY date(timestamp)
        ORDER BY date DESC
    ''')
    daily_stats = []
    for row in cursor.fetchall():
        daily_stats.append({
            "date": row[0],
            "count": row[1],
            "violations": row[2]
        })

    conn.close()

    return {
        "total_detections": total_detections,
        "total_violations": total_violations,
        "total_phones_detected": total_phones,
        "violation_rate": (total_violations / total_detections * 100) if total_detections > 0 else 0,
        "daily_stats": daily_stats
    }


@router.get("/report/pdf")
async def get_pdf_report():
    fd, output_path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)

    generate_pdf_report(output_path)

    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=f"phone_detection_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
        background=BackgroundTask(os.remove, output_path),
    )


@router.get("/report/excel")
async def get_excel_report():
    fd, output_path = tempfile.mkstemp(suffix=".xlsx")
    os.close(fd)

    generate_excel_report(output_path)

    return FileResponse(
        output_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"phone_detection_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
        background=BackgroundTask(os.remove, output_path),
    )
