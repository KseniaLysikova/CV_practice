import os
import sqlite3
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle
)

from app.core.config import DB_PATH


def _pick_font_name():
    font_name = "Helvetica"

    windows_fonts = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/ARIAL.TTF",
    ]

    for font_path in windows_fonts:
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont("Arial", font_path))
                font_name = "Arial"
                break
            except Exception:
                continue

    return font_name


def generate_pdf_report(output_path):
    """
    Генерация PDF отчёта
    """
    font_name = _pick_font_name()

    doc = SimpleDocTemplate(output_path, pagesize=A4)
    story = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontSize=24,
        textColor=colors.HexColor("#667eea"),
        spaceAfter=30,
        alignment=1,
        fontName=font_name,
        encoding="utf-8",
    )

    heading2_style = ParagraphStyle(
        "CustomHeading2",
        parent=styles["Heading2"],
        fontName=font_name,
        encoding="utf-8",
    )

    normal_style = ParagraphStyle(
        "CustomNormal",
        parent=styles["Normal"],
        fontName=font_name,
        encoding="utf-8",
    )

    story.append(
        Paragraph("Отчет по детекции телефонов на экзаменах", title_style)
    )
    story.append(Spacer(1, 0.2 * inch))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM detections")
    total_detections = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM detections WHERE has_violation = 1")
    total_violations = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(total_phones) FROM detections")
    total_phones = cursor.fetchone()[0] or 0

    story.append(Paragraph("Общая статистика", heading2_style))
    story.append(Spacer(1, 0.1 * inch))

    stats_data = [
        ["Показатель", "Значение"],
        ["Всего проверок", str(total_detections)],
        ["Нарушений обнаружено", str(total_violations)],
        ["Всего телефонов обнаружено", str(total_phones)],
        [
            "Процент нарушений",
            f"{(total_violations / total_detections * 100) if total_detections > 0 else 0:.2f}%",
        ],
    ]

    stats_table = Table(stats_data, colWidths=[4 * inch, 2 * inch])
    stats_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#667eea")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("FONTNAME", (0, 0), (-1, 0), font_name),
                ("FONTSIZE", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                ("FONTNAME", (0, 1), (-1, -1), font_name),
                ("GRID", (0, 0), (-1, -1), 1, colors.black),
            ]
        )
    )
    story.append(stats_table)
    story.append(Spacer(1, 0.3 * inch))

    story.append(Paragraph("История детекций", heading2_style))
    story.append(Spacer(1, 0.1 * inch))

    cursor.execute(
        """
        SELECT timestamp, file_type, file_name, total_phones, has_violation
        FROM detections
        ORDER BY timestamp DESC
        LIMIT 20
        """
    )
    rows = cursor.fetchall()
    conn.close()

    if rows:
        history_data = [["Дата/Время", "Тип", "Файл", "Телефонов", "Нарушение"]]
        for row in rows:
            ts = row[0] or ""
            file_type = row[1] or ""
            file_name = row[2] or "N/A"
            total = row[3] or 0
            has_violation = bool(row[4])

            history_data.append(
                [
                    ts[:19] if len(ts) > 19 else ts,
                    file_type,
                    (file_name[:30] + "…") if file_name and len(file_name) > 30 else file_name,
                    str(total),
                    "Да" if has_violation else "Нет",
                ]
            )

        history_table = Table(
            history_data,
            colWidths=[1.5 * inch, 0.8 * inch, 2 * inch, 0.8 * inch, 0.8 * inch],
        )
        history_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#764ba2")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("FONTNAME", (0, 0), (-1, 0), font_name),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    ("FONTSIZE", (0, 1), (-1, -1), 8),
                    ("FONTNAME", (0, 1), (-1, -1), font_name),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                    ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
                ]
            )
        )
        story.append(history_table)
    else:
        story.append(Paragraph("Нет данных", normal_style))

    story.append(Spacer(1, 0.2 * inch))
    story.append(
        Paragraph(
            f"Отчет сгенерирован: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            normal_style,
        )
    )

    doc.build(story)


def generate_excel_report(output_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Отчёт"

    header_fill = PatternFill(
        start_color="667eea",
        end_color="667eea",
        fill_type="solid"
    )
    header_font = Font(bold=True, color="FFFFFF", size=12)
    title_font = Font(bold=True, size=16, color="667eea")
    violation_fill = PatternFill(
        start_color="ffcccc",
        end_color="ffcccc",
        fill_type="solid"
    )

    ws['A1'] = "Отчёт по детекции телефонов на экзаменах"
    ws['A1'].font = title_font
    ws.merge_cells('A1:E1')
    ws['A1'].alignment = Alignment(horizontal='center')

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) FROM detections')
    total_detections = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM detections WHERE has_violation = 1')
    total_violations = cursor.fetchone()[0]

    cursor.execute('SELECT SUM(total_phones) FROM detections')
    total_phones = cursor.fetchone()[0] or 0

    row = 3
    ws[f'A{row}'] = "Общая статистика"
    ws[f'A{row}'].font = Font(bold=True, size=14)
    row += 1

    stats_headers = ['Показатель', 'Значение']
    for col, header in enumerate(stats_headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    row += 1
    stats_data = [
        ['Всего проверок', total_detections],
        ['Нарушений обнаружено', total_violations],
        ['Всего телефонов обнаружено', total_phones],
        [
            'Процент нарушений',
            f"{
                (total_violations / total_detections * 100)
                if total_detections > 0 else 0:.2f
            }%"
        ]
    ]

    for stat_row in stats_data:
        for col, value in enumerate(stat_row, 1):
            ws.cell(row=row, column=col, value=value)
        row += 1

    row += 2

    ws[f'A{row}'] = "История детекций"
    ws[f'A{row}'].font = Font(bold=True, size=14)
    row += 1

    headers = [
        'ID',
        'Дата/Время',
        'Тип файла',
        'Имя файла',
        'Количество телефонов',
        'Нарушение'
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    row += 1

    cursor.execute('''
        SELECT id, timestamp, file_type, file_name, total_phones, has_violation
        FROM detections
        ORDER BY timestamp DESC
    ''')

    for db_row in cursor.fetchall():
        for col, value in enumerate(db_row, 1):
            cell = ws.cell(row=row, column=col, value=value)
            if col == 6 and value:
                cell.fill = violation_fill
        row += 1

    conn.close()

    ws.column_dimensions['A'].width = 10
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 30
    ws.column_dimensions['E'].width = 20
    ws.column_dimensions['F'].width = 12

    wb.save(output_path)
