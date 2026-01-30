import requests
import streamlit as st

API_BASE_URL = "http://localhost:8000"


def check_api_connection() -> bool:
    try:
        r = requests.get(f"{API_BASE_URL}/", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def detect_objects_image(image_bytes, filename):
    try:
        files = {"file": (filename, image_bytes, "image/jpeg")}
        r = requests.post(f"{API_BASE_URL}/detect", files=files, timeout=60)

        if r.status_code == 200:
            return r.json()

        st.error(f"Ошибка API: {r.status_code}")
        return None

    except requests.exceptions.ConnectionError:
        st.error("Не удается подключиться к серверу.")
        return None
    except Exception as e:
        st.error(f"Ошибка: {e}")
        return None


def get_history(limit=50):
    try:
        r = requests.get(f"{API_BASE_URL}/history?limit={limit}", timeout=10)
        return r.json() if r.status_code == 200 else None
    except BaseException:
        return None


def get_statistics():
    try:
        r = requests.get(f"{API_BASE_URL}/statistics", timeout=10)
        return r.json() if r.status_code == 200 else None
    except BaseException:
        return None


def get_model_info():
    try:
        r = requests.get(f"{API_BASE_URL}/model-info", timeout=5)
        return r.json() if r.status_code == 200 else None
    except BaseException:
        return None


def get_report_pdf():
    try:
        r = requests.get(f"{API_BASE_URL}/report/pdf", timeout=60)
        return r.content if r.status_code == 200 else None
    except BaseException:
        return None


def get_report_excel():
    try:
        r = requests.get(f"{API_BASE_URL}/report/excel", timeout=60)
        return r.content if r.status_code == 200 else None
    except BaseException:
        return None
