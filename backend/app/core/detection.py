import base64
from datetime import datetime
import io

import cv2
from fastapi import HTTPException
import numpy as np
from PIL import Image
from ultralytics import YOLO

from app.core.config import PHONE_CLASS_ID, PHONE_CLASS_NAME
from app.core.storage import save_detection_history


def process_image(image_bytes, filename="image.jpg"):
    try:
        model = YOLO("yolov8n.pt")

        image = Image.open(io.BytesIO(image_bytes))
        if image.mode != "RGB":
            image = image.convert("RGB")

        image_array = np.array(image)
        results = model(image_array)

        detections = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = box.conf[0].cpu().numpy()
                class_id = int(box.cls[0].cpu().numpy())
                class_name = model.names[class_id]

                if class_id == PHONE_CLASS_ID or class_name == PHONE_CLASS_NAME:
                    detections.append(
                        {
                            "class": class_name,
                            "confidence": float(confidence),
                            "bbox": {"x1": float(x1), "y1": float(y1), "x2": float(x2), "y2": float(y2)},
                        }
                    )

        img_with_detections = np.array(image)
        for det in detections:
            x1 = int(det["bbox"]["x1"])
            y1 = int(det["bbox"]["y1"])
            x2 = int(det["bbox"]["x2"])
            y2 = int(det["bbox"]["y2"])

            cv2.rectangle(img_with_detections, (x1, y1), (x2, y2), (0, 0, 255), 2)
            label = f"{det['class']} {det['confidence']:.2f}"
            cv2.putText(
                img_with_detections,
                label,
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 255),
                2,
            )

        annotated_image = Image.fromarray(img_with_detections)
        buffer = io.BytesIO()
        annotated_image.save(buffer, format="JPEG")
        img_str = base64.b64encode(buffer.getvalue()).decode()

        save_detection_history("image", filename, detections)

        return {
            "detections": detections,
            "annotated_image": img_str,
            "total_objects": len(detections),
            "has_violation": len(detections) > 0,
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка обработки изображения: {str(e)}"
        )
