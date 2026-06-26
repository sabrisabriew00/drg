"""Export service for generating Excel and PDF reports."""

import io
from datetime import date
from typing import Any


def export_to_excel(data: dict, report_type: str) -> bytes:
    """Generate Excel bytes from report data using openpyxl."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        raise RuntimeError("openpyxl is required for Excel export. Install with: pip install openpyxl")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = report_type.replace("_", " ").title()

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")

    def write_header(row_num: int, cols: list[str]):
        for col_idx, col in enumerate(cols, start=1):
            cell = ws.cell(row=row_num, column=col_idx, value=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

    row = 1
    ws.cell(row=row, column=1, value=f"Report: {report_type.replace('_', ' ').title()}")
    ws.cell(row=row, column=1).font = Font(bold=True, size=14)
    row += 1
    ws.cell(row=row, column=1, value=f"Generated: {date.today().isoformat()}")
    row += 2

    if report_type == "profit_loss":
        write_header(row, ["Section", "Category", "Amount"])
        row += 1
        if "revenue" in data:
            for item in data["revenue"].get("breakdown", []):
                ws.cell(row=row, column=1, value="Revenue")
                ws.cell(row=row, column=2, value=item.get("category", ""))
                ws.cell(row=row, column=3, value=item.get("amount", 0))
                row += 1
            ws.cell(row=row, column=1, value="Total Revenue")
            ws.cell(row=row, column=1).font = Font(bold=True)
            ws.cell(row=row, column=3, value=data["revenue"].get("total", 0))
            ws.cell(row=row, column=3).font = Font(bold=True)
            row += 2

        if "expenses" in data:
            for item in data["expenses"].get("breakdown", []):
                ws.cell(row=row, column=1, value="Expense")
                ws.cell(row=row, column=2, value=item.get("category", ""))
                ws.cell(row=row, column=3, value=item.get("amount", 0))
                row += 1
            ws.cell(row=row, column=1, value="Total Expenses")
            ws.cell(row=row, column=1).font = Font(bold=True)
            ws.cell(row=row, column=3, value=data["expenses"].get("total", 0))
            ws.cell(row=row, column=3).font = Font(bold=True)
            row += 2

        ws.cell(row=row, column=1, value="Net Income")
        ws.cell(row=row, column=1).font = Font(bold=True)
        ws.cell(row=row, column=3, value=data.get("net_income", 0))
        ws.cell(row=row, column=3).font = Font(bold=True)

    elif report_type == "cash_flow":
        write_header(row, ["Month", "Income", "Expenses", "Net"])
        row += 1
        for item in data.get("monthly_breakdown", []):
            ws.cell(row=row, column=1, value=item.get("month", ""))
            ws.cell(row=row, column=2, value=item.get("income", 0))
            ws.cell(row=row, column=3, value=item.get("expense", 0))
            ws.cell(row=row, column=4, value=item.get("net", 0))
            row += 1

    else:
        # Generic flat key-value export
        write_header(row, ["Field", "Value"])
        row += 1
        for key, value in data.items():
            if not isinstance(value, (dict, list)):
                ws.cell(row=row, column=1, value=key)
                ws.cell(row=row, column=2, value=str(value))
                row += 1

    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()


def export_to_pdf(data: dict, report_type: str) -> bytes:
    """Generate PDF bytes from report data using reportlab."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    except ImportError:
        raise RuntimeError("reportlab is required for PDF export. Install with: pip install reportlab")

    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter, topMargin=0.75 * inch, bottomMargin=0.75 * inch)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle("title", parent=styles["Title"], spaceAfter=12)
    heading_style = ParagraphStyle("heading", parent=styles["Heading2"], spaceAfter=6)
    normal_style = styles["Normal"]

    story.append(Paragraph(f"{report_type.replace('_', ' ').title()} Report", title_style))
    story.append(Paragraph(f"Generated: {date.today().isoformat()}", normal_style))
    story.append(Spacer(1, 0.3 * inch))

    table_style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ])

    if report_type == "profit_loss":
        story.append(Paragraph("Revenue", heading_style))
        rev_data = [["Category", "Amount"]]
        for item in data.get("revenue", {}).get("breakdown", []):
            rev_data.append([item.get("category", ""), f"${item.get('amount', 0):,.2f}"])
        rev_data.append(["Total Revenue", f"${data.get('revenue', {}).get('total', 0):,.2f}"])
        t = Table(rev_data, colWidths=[4 * inch, 2 * inch])
        t.setStyle(table_style)
        story.append(t)
        story.append(Spacer(1, 0.2 * inch))

        story.append(Paragraph("Expenses", heading_style))
        exp_data = [["Category", "Amount"]]
        for item in data.get("expenses", {}).get("breakdown", []):
            exp_data.append([item.get("category", ""), f"${item.get('amount', 0):,.2f}"])
        exp_data.append(["Total Expenses", f"${data.get('expenses', {}).get('total', 0):,.2f}"])
        t = Table(exp_data, colWidths=[4 * inch, 2 * inch])
        t.setStyle(table_style)
        story.append(t)
        story.append(Spacer(1, 0.2 * inch))

        summary_data = [
            ["Net Income", f"${data.get('net_income', 0):,.2f}"],
            ["Profit Margin", f"{data.get('profit_margin', 0):.1f}%"],
        ]
        t = Table(summary_data, colWidths=[4 * inch, 2 * inch])
        t.setStyle(table_style)
        story.append(t)

    elif report_type == "cash_flow":
        cf_data = [["Month", "Income", "Expenses", "Net"]]
        for item in data.get("monthly_breakdown", []):
            cf_data.append([
                item.get("month", ""),
                f"${item.get('income', 0):,.2f}",
                f"${item.get('expense', 0):,.2f}",
                f"${item.get('net', 0):,.2f}",
            ])
        t = Table(cf_data, colWidths=[1.5 * inch, 1.7 * inch, 1.7 * inch, 1.7 * inch])
        t.setStyle(table_style)
        story.append(t)

    else:
        rows = [["Field", "Value"]]
        for key, value in data.items():
            if not isinstance(value, (dict, list)):
                rows.append([key, str(value)])
        t = Table(rows, colWidths=[3 * inch, 3 * inch])
        t.setStyle(table_style)
        story.append(t)

    doc.build(story)
    return output.getvalue()
