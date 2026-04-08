"""
Report generation — produces CSV and PDF attendance reports.
"""

import csv
import io
from datetime import date
from typing import List, Optional

from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
)
from crud import get_attendance_records


def generate_csv(
    store,
    *,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    class_: Optional[str] = None,
    status: Optional[str] = None,
) -> StreamingResponse:
    """Generate a CSV report of attendance records."""
    records, _ = get_attendance_records(
        store,
        date_from=date_from,
        date_to=date_to,
        class_=class_,
        status=status,
        limit=100_000,  # no practical limit for reports
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Student ID",
            "Name",
            "Roll Number",
            "Class",
            "Date",
            "Check-In",
            "Check-Out",
            "Status",
            "Confidence",
        ]
    )
    for r in records:
        writer.writerow(
            [
                r["student_id"],
                r["student_name"],
                r["roll_number"],
                r["class"],
                r["date"],
                r["check_in_time"],
                r["check_out_time"],
                r["status"],
                r["confidence_score"],
            ]
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance_report.csv"},
    )


def generate_pdf(
    store,
    *,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    class_: Optional[str] = None,
    status: Optional[str] = None,
) -> StreamingResponse:
    """Generate a PDF attendance report."""
    records, _ = get_attendance_records(
        store,
        date_from=date_from,
        date_to=date_to,
        class_=class_,
        status=status,
        limit=100_000,
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    # Header
    elements.append(Paragraph("Attendance Report", styles["Title"]))
    elements.append(Spacer(1, 12))

    # Filter info
    filter_text = f"Generated: {date.today().isoformat()}"
    if class_:
        filter_text += f" | Class: {class_}"
    if date_from:
        filter_text += f" | From: {date_from.isoformat()}"
    if date_to:
        filter_text += f" | To: {date_to.isoformat()}"
    elements.append(Paragraph(filter_text, styles["Normal"]))
    elements.append(Spacer(1, 18))

    # Table data
    data = [
        [
            "Name",
            "Roll No.",
            "Class",
            "Date",
            "Check-In",
            "Status",
        ]
    ]
    for r in records:
        data.append(
            [
                r["student_name"],
                r["roll_number"],
                r["class"],
                str(r["date"]),
                str(r["check_in_time"])[:16] if r["check_in_time"] else "—",
                r["status"],
            ]
        )

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                ("FONTSIZE", (0, 1), (-1, -1), 9),
                ("TOPPADDING", (0, 1), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
            ]
        )
    )
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)

    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=attendance_report.pdf"},
    )
