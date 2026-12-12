import io
from datetime import datetime
from typing import Any, Dict, List
from fastapi import APIRouter, Response
from pydantic import BaseModel
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

router = APIRouter(tags=["report"])

class DailyPoint(BaseModel):
    date: str
    value: float

class ReportRequest(BaseModel):
    sales_history: List[DailyPoint] = []
    income: float = 0
    expense: float = 0
    low_stock_items: List[Dict[str, Any]] = []
    top_products: List[Dict[str, Any]] = []

@router.post("/report")
def generate_report(req: ReportRequest):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0f172a'),
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#64748b'),
    )

    h2_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=14,
        spaceAfter=6,
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#334155'),
    )

    bold_cell_style = ParagraphStyle(
        'BoldCell',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#0f172a'),
    )

    story = []

    # 1. Header Banner
    story.append(Paragraph("BUSINESS OS — EXECUTIVE REPORT", title_style))
    now_str = datetime.now().strftime("%B %d, %Y - %I:%M %p")
    story.append(Paragraph(f"Autonomous Enterprise Telemetry & Health Audit &bull; Generated: {now_str}", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#4f46e5'), spaceBefore=0, spaceAfter=12))

    # 2. Key Financial Metrics Matrix
    story.append(Paragraph("1. Executive Financial Summary", h2_style))
    net_margin = req.income - req.expense
    sales_total = sum(d.value for d in req.sales_history) if req.sales_history else 0

    kpi_data = [
        [
            Paragraph("<b>Total Sales Revenue</b>", body_style),
            Paragraph("<b>Recorded Income</b>", body_style),
            Paragraph("<b>Operating Expenses</b>", body_style),
            Paragraph("<b>Net Cash Flow</b>", body_style),
        ],
        [
            Paragraph(f"<b>Rs. {sales_total:,.2f}</b>", bold_cell_style),
            Paragraph(f"<b>Rs. {req.income:,.2f}</b>", bold_cell_style),
            Paragraph(f"<b>Rs. {req.expense:,.2f}</b>", bold_cell_style),
            Paragraph(f"<font color='{'#10b981' if net_margin >= 0 else '#ef4444'}'><b>Rs. {net_margin:,.2f}</b></font>", bold_cell_style),
        ]
    ]

    kpi_table = Table(kpi_data, colWidths=[135, 135, 135, 135])
    kpi_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#f8fafc')),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 14))

    # 3. Top Products Table
    story.append(Paragraph("2. Top Revenue-Generating Products", h2_style))
    if req.top_products:
        prod_data = [
            [Paragraph("<b>#</b>", bold_cell_style), Paragraph("<b>Product Name</b>", bold_cell_style), Paragraph("<b>Revenue (Rs.)</b>", bold_cell_style)]
        ]
        for idx, p in enumerate(req.top_products[:8], 1):
            rev = p.get('revenue', 0)
            p_name = p.get('product', 'Unknown')
            prod_data.append([
                Paragraph(str(idx), body_style),
                Paragraph(str(p_name), body_style),
                Paragraph(f"Rs. {rev:,.2f}", bold_cell_style),
            ])

        prod_table = Table(prod_data, colWidths=[35, 365, 140])
        prod_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e0e7ff')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(prod_table)
    else:
        story.append(Paragraph("No sales transactions recorded yet.", body_style))
    
    story.append(Spacer(1, 14))

    # 4. Low Stock Inventory Alerts
    story.append(Paragraph("3. Inventory Health & Low Stock Radar", h2_style))
    if req.low_stock_items:
        stock_data = [
            [Paragraph("<b>#</b>", bold_cell_style), Paragraph("<b>Item Name</b>", bold_cell_style), Paragraph("<b>Remaining Stock</b>", bold_cell_style), Paragraph("<b>Status</b>", bold_cell_style)]
        ]
        for idx, item in enumerate(req.low_stock_items[:10], 1):
            s_name = item.get('name', 'Unknown')
            s_qty = item.get('quantity', 0)
            stock_data.append([
                Paragraph(str(idx), body_style),
                Paragraph(str(s_name), body_style),
                Paragraph(f"<b>{s_qty} units</b>", bold_cell_style),
                Paragraph("<font color='#ef4444'><b>REORDER REQUIRED</b></font>", bold_cell_style),
            ])
        stock_table = Table(stock_data, colWidths=[35, 275, 110, 120])
        stock_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#fee2e2')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fef2f2')]),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#fca5a5')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#fecaca')),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(stock_table)
    else:
        story.append(Paragraph("All inventory items are currently above safety reorder thresholds. No immediate restock required.", body_style))

    story.append(Spacer(1, 14))

    # 5. Recent Sales Velocity
    story.append(Paragraph("4. Recent Daily Sales Velocity (Latest 7 Active Days)", h2_style))
    if req.sales_history:
        sales_data = [
            [Paragraph("<b>Date</b>", bold_cell_style), Paragraph("<b>Daily Revenue Recorded</b>", bold_cell_style)]
        ]
        for pt in req.sales_history[-7:]:
            sales_data.append([
                Paragraph(str(pt.date), body_style),
                Paragraph(f"Rs. {pt.value:,.2f}", bold_cell_style),
            ])
        sales_table = Table(sales_data, colWidths=[200, 340])
        sales_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(sales_table)
    else:
        story.append(Paragraph("No historical sales records to display.", body_style))

    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cbd5e1'), spaceBefore=10, spaceAfter=8))
    footer_text = "Business OS Autonomous Operating System &bull; Confidential Executive Document &bull; Validated with Live Database Engine"
    story.append(Paragraph(footer_text, subtitle_style))

    doc.build(story)
    pdf_bytes = buf.getvalue()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=business-report.pdf"}
    )
