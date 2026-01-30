import base64
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from api import (
    check_api_connection,
    detect_objects_image,
    get_history,
    get_model_info,
    get_report_excel,
    get_report_pdf,
    get_statistics,
)
from styles import CSS, FOOTER_HTML, MAIN_HEADER_HTML, violation_html


def format_timestamp(ts: str) -> str:
    return ts[:19] if len(ts) > 19 else ts


st.set_page_config(
    page_title="Детекция телефонов на экзаменах",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(CSS, unsafe_allow_html=True)
st.markdown(MAIN_HEADER_HTML, unsafe_allow_html=True)

if not check_api_connection():
    st.error("Не удается подключиться к API серверу.")
    st.stop()

tab1, tab2, tab3 = st.tabs(["🔍 Детекция", "📊 Статистика", "📜 История"])

with tab1:
    st.markdown("### Загрузка изображения для анализа")

    uploaded_file = st.file_uploader(
        "Выберите изображение",
        type=["jpg", "jpeg", "png", "gif", "bmp"],
        help="Поддерживаются форматы: JPG, PNG, GIF, BMP",
    )

    if uploaded_file is not None:
        col1, col2 = st.columns([1, 1])

        with col1:
            st.markdown("### Исходное изображение")

            image_bytes = uploaded_file.read()
            st.image(
                image_bytes,
                caption="Загруженное изображение",
                use_container_width=True,
            )

            if st.button(
                "Начать детекцию",
                type="primary",
                use_container_width=True
            ):
                with st.spinner("Обработка изображения..."):
                    result = detect_objects_image(
                        image_bytes,
                        uploaded_file.name
                    )

                if result:
                    st.session_state["detection_result"] = result
                    st.session_state["file_type"] = "image"
                    st.success("Детекция завершена!")

        with col2:
            st.markdown("### Результат детекции")

            result = st.session_state.get("detection_result")
            is_image = st.session_state.get("file_type") == "image"

            if result and is_image and result.get("annotated_image"):
                annotated_img = base64.b64decode(result["annotated_image"])
                st.image(
                    annotated_img,
                    caption="Результат детекции",
                    use_container_width=True,
                )

                st.markdown(
                    violation_html(bool(result.get("has_violation"))),
                    unsafe_allow_html=True,
                )

                st.metric(
                    "Обнаружено телефонов",
                    result.get("total_objects", 0)
                )

                img_data = base64.b64decode(result["annotated_image"])
                st.download_button(
                    label="📥 Скачать результат",
                    data=img_data,
                    file_name=f"detection_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg",
                    mime="image/jpeg",
                )

                detections = result.get("detections") or []
                if detections:
                    st.markdown("### Детали детекций")
                    detections_df = pd.DataFrame(
                        [
                            {
                                "Уверенность %": round(d["confidence"] * 100, 2),
                                "X1": round(d["bbox"]["x1"], 0),
                                "Y1": round(d["bbox"]["y1"], 0),
                                "X2": round(d["bbox"]["x2"], 0),
                                "Y2": round(d["bbox"]["y2"], 0),
                            }
                            for d in detections
                        ]
                    )
                    st.dataframe(
                        detections_df,
                        use_container_width=True,
                        hide_index=True,
                    )
            else:
                st.info(
                    "Загрузите изображение и нажмите 'Начать детекцию' "
                    "для получения результатов"
                )

with tab2:
    st.markdown("### Общая статистика")

    stats = get_statistics()
    if not stats:
        st.info("Нет данных для отображения статистики")
    else:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Всего проверок", stats.get("total_detections", 0))
        col2.metric("Нарушений", stats.get("total_violations", 0))
        col3.metric("Телефонов обнаружено", stats.get("total_phones_detected", 0))
        col4.metric("Процент нарушений", f"{stats.get('violation_rate', 0):.1f}%")

        st.markdown("### Визуализация статистики")

        total_detections = stats.get("total_detections", 0)
        total_violations = stats.get("total_violations", 0)

        if total_detections > 0:
            fig_bar = go.Figure(
                data=[
                    go.Bar(
                        x=["Всего проверок", "Нарушений"],
                        y=[total_detections, total_violations],
                        marker_color=["#667eea", "#ff6b6b"],
                    )
                ]
            )
            fig_bar.update_layout(title="Сравнение проверок и нарушений")
            st.plotly_chart(fig_bar, use_container_width=True)

        daily_stats = stats.get("daily_stats") or []
        if daily_stats:
            daily_df = pd.DataFrame(daily_stats)

            fig_daily = go.Figure()
            fig_daily.add_trace(
                go.Bar(
                    x=daily_df["date"],
                    y=daily_df["count"],
                    name="Проверок",
                    marker_color="#667eea",
                )
            )
            fig_daily.add_trace(
                go.Bar(
                    x=daily_df["date"],
                    y=daily_df["violations"],
                    name="Нарушений",
                    marker_color="#ff6b6b",
                )
            )
            fig_daily.update_layout(
                title="Статистика за последние 7 дней",
                xaxis_title="Дата",
                yaxis_title="Количество",
                barmode="group",
            )
            st.plotly_chart(fig_daily, use_container_width=True)

        st.markdown("### 📄 Экспорт отчётов")

        if st.button(
            "Сформировать отчёт",
            type="primary",
            use_container_width=True
        ):
            with st.spinner("⏳ Генерация отчётов..."):
                pdf = get_report_pdf()
                xlsx = get_report_excel()

            now = datetime.now().strftime("%Y%m%d_%H%M%S")
            st.session_state["pdf_report"] = pdf
            st.session_state["excel_report"] = xlsx
            st.session_state["pdf_filename"] = f"report_{now}.pdf"
            st.session_state["excel_filename"] = f"report_{now}.xlsx"

            if pdf:
                st.success("PDF отчёт сформирован!")
            else:
                st.error("Ошибка генерации PDF отчёта")

            if xlsx:
                st.success("Excel отчёт сформирован!")
            else:
                st.error("Ошибка генерации Excel отчёта")

        if st.session_state.get("pdf_report"):
            st.markdown("---")
            st.markdown("#### 📥 Скачать отчёты")

            col_dl1, col_dl2 = st.columns(2)

            col_dl1.download_button(
                label="📄 Скачать PDF отчёт",
                data=st.session_state["pdf_report"],
                file_name=st.session_state["pdf_filename"],
                mime="application/pdf",
                use_container_width=True,
            )

            if st.session_state.get("excel_report"):
                col_dl2.download_button(
                    label="📊 Скачать Excel отчёт",
                    data=st.session_state["excel_report"],
                    file_name=st.session_state["excel_filename"],
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )

with tab3:
    st.markdown("### 📜 История детекций")

    limit = st.slider("Количество записей", 10, 100, 50)

    history_data = get_history(limit)
    history = (history_data or {}).get("history") or []

    if not history:
        st.info("История детекций пуста")
    else:
        df_history = pd.DataFrame(
            [
                {
                    "Дата/Время": format_timestamp(h["timestamp"]),
                    "Тип": h["file_type"],
                    "Файл": h["file_name"],
                    "Телефонов": h["total_phones"],
                    "Нарушение": "Да" if h["has_violation"] else "Нет",
                }
                for h in history
            ]
        )
        st.dataframe(df_history, use_container_width=True, hide_index=True)

        st.markdown("### Фильтры")
        col_f1, col_f2 = st.columns(2)

        filter_violation = col_f1.selectbox(
            "Фильтр по нарушениям",
            ["Все", "Только нарушения", "Без нарушений"],
        )
        filter_type = col_f2.selectbox("Фильтр по типу", ["Все", "image"])

        filtered = history
        if filter_violation == "Только нарушения":
            filtered = [h for h in filtered if h["has_violation"]]
        elif filter_violation == "Без нарушений":
            filtered = [h for h in filtered if not h["has_violation"]]

        if filter_type != "Все":
            filtered = [h for h in filtered if h["file_type"] == filter_type]

        if filtered:
            st.markdown(f"### Отфильтрованные результаты ({len(filtered)})")
            df_filtered = pd.DataFrame(
                [
                    {
                        "Дата/Время": format_timestamp(h["timestamp"]),
                        "Тип": h["file_type"],
                        "Файл": h["file_name"],
                        "Телефонов": h["total_phones"],
                        "Нарушение": "Да" if h["has_violation"] else "Нет",
                    }
                    for h in filtered
                ]
            )
            st.dataframe(
                df_filtered,
                use_container_width=True,
                hide_index=True
            )

    st.markdown("### 🤖 Информация о модели")
    model_info = get_model_info()
    if model_info:
        st.json(model_info)
    else:
        st.info("Не удалось получить информацию о модели")

st.markdown("---")
st.markdown(FOOTER_HTML, unsafe_allow_html=True)
