CSS = """
<style>
    .stTabs [data-baseweb="tab"] { transition: none !important; }
    .stTabs [data-baseweb="tab-panel"] { opacity: 1 !important; }
    .element-container { opacity: 1 !important; }
    section[data-testid="stSidebar"] { transition: none !important; }
    div[data-testid="stDecoration"] { display: none; }
    .stTabs [data-baseweb="tab-list"] button { transition: none !important; }

    .main-header {
        text-align: center;
        padding: 2rem 0;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .violation-alert {
        background-color: #ffcccc;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #ff0000;
        margin: 1rem 0;
    }
    .no-violation {
        background-color: #ccffcc;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #00ff00;
        margin: 1rem 0;
    }
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 500;
    }
    .stButton > button:hover {
        background: linear-gradient(90deg, #5a6fd8 0%, #6a4190 100%);
        color: white;
    }
</style>
"""

MAIN_HEADER_HTML = """
<div class="main-header">
    <h1>📱 Детекция использования телефонов на экзаменах</h1>
    <p>Система мониторинга для выявления использования мобильных телефонов во время экзаменов</p>
</div>
"""

FOOTER_HTML = """
<div style="text-align: center; color: #666; padding: 1rem;">
    <p>📱 Детекция телефонов на экзаменах | Powered by YOLOv8 & Streamlit</p>
</div>
"""


def violation_html(has_violation):
    if has_violation:
        return """
        <div class="violation-alert">
            <h3>Нарушение обнаружено!</h3>
            <p>Обнаружено использование телефона на экзамене</p>
        </div>
        """
    return """
    <div class="no-violation">
        <h3>Нарушений не обнаружено</h3>
        <p>Телефоны не обнаружены на изображении</p>
    </div>
    """
