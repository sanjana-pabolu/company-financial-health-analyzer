"""
PDF Report Generator for Company Financial Health Analyzer
Generates an executive 1-page PDF financial health diagnostic report using ReportLab.
"""

import io
from datetime import datetime
from typing import Dict, Any, List
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
)


def generate_company_pdf_report(
    company_name: str,
    ticker: str,
    sector: str,
    industry: str,
    latest_score_data: Dict[str, Any],
    historical_scores: List[Dict[str, Any]],
    sector_benchmark: Dict[str, Any],
    diagnostic_summary: Dict[str, Any]
) -> bytes:
    """
    Builds a professional 1-page financial diagnostic PDF report.
    Returns PDF bytes.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=32,
        bottomMargin=32
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=17,
        leading=21,
        textColor=colors.HexColor('#0f172a')
    )
    
    subtitle_style = ParagraphStyle(
        'ReportSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor('#64748b')
    )

    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10.5,
        leading=13.5,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=3
    )

    body_style = ParagraphStyle(
        'ReportBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#334155')
    )

    badge_style_safe = ParagraphStyle(
        'BadgeSafe',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=colors.HexColor('#065f46'),
        alignment=1
    )

    badge_style_grey = ParagraphStyle(
        'BadgeGrey',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=colors.HexColor('#92400e'),
        alignment=1
    )

    badge_style_distress = ParagraphStyle(
        'BadgeDistress',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=colors.HexColor('#991b1b'),
        alignment=1
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#1e293b')
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor('#334155')
    )

    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor('#0f172a')
    )

    story = []

    # 1. Header with Title & Date
    header_data = [
        [
            Paragraph(f"<b>{company_name} ({ticker})</b>", title_style),
            Paragraph(f"<b>Financial Health & Distress Risk Report</b><br/>Generated: {datetime.now().strftime('%b %d, %Y')}", subtitle_style)
        ],
        [
            Paragraph(f"Sector: <b>{sector}</b> | Industry: <b>{industry}</b> | Model: <b>Altman Z-Score (1968)</b>", subtitle_style),
            Paragraph("Confidential & Proprietary Diagnostics", subtitle_style)
        ]
    ]
    header_table = Table(header_data, colWidths=[330, 210])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2563eb'), spaceAfter=6, spaceBefore=2))

    # 2. Executive Score Banner Card
    z = latest_score_data["z_score"]
    zone = latest_score_data["zone"]
    
    if zone == "Safe Zone":
        badge_style = badge_style_safe
        card_bg = colors.HexColor('#d1fae5')
        border_color = colors.HexColor('#10b981')
        status_text = "SAFE ZONE (Low Default Risk)"
    elif zone == "Grey Zone":
        badge_style = badge_style_grey
        card_bg = colors.HexColor('#fef3c7')
        border_color = colors.HexColor('#f59e0b')
        status_text = "GREY ZONE (Moderate Risk)"
    else:
        badge_style = badge_style_distress
        card_bg = colors.HexColor('#fee2e2')
        border_color = colors.HexColor('#ef4444')
        status_text = "DISTRESS ZONE (High Risk)"

    score_card_content = [
        [
            Paragraph(f"Altman Z-Score: <b>{z:.2f}</b>", badge_style),
            Paragraph(f"Status: <b>{status_text}</b>", badge_style),
            Paragraph(f"Latest Period: <b>{latest_score_data.get('year', 'Latest')}</b>", subtitle_style)
        ]
    ]
    score_card = Table(score_card_content, colWidths=[180, 260, 100])
    score_card.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), card_bg),
        ('BOX', (0, 0), (-1, -1), 1.2, border_color),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(score_card)
    story.append(Spacer(1, 6))

    # 3. Executive Summary & Diagnostic Narrative
    story.append(Paragraph("<b>Executive Summary & Risk Narrative</b>", section_heading))
    story.append(Paragraph(diagnostic_summary.get("summary_paragraph", ""), body_style))
    story.append(Spacer(1, 5))

    # 4. Five Altman Ratio Components Table
    story.append(Paragraph("<b>Altman 5-Ratio Decomposition & Component Contribution</b>", section_heading))
    
    ratios = latest_score_data["ratios"]
    ratio_table_data = [
        [
            Paragraph("Ratio", table_header_style),
            Paragraph("Metric Description", table_header_style),
            Paragraph("Formula", table_header_style),
            Paragraph("Raw Value", table_header_style),
            Paragraph("Weight", table_header_style),
            Paragraph("Contribution", table_header_style),
            Paragraph("Status", table_header_style)
        ]
    ]

    for k in ["A", "B", "C", "D", "E"]:
        r = ratios[k]
        val = r["ratio"]
        contrib = r["contribution"]
        weight = r["weight"]
        
        formula_map = {
            "A": "Working Capital / Total Assets",
            "B": "Retained Earnings / Total Assets",
            "C": "EBIT / Total Assets",
            "D": "Mkt Cap / Total Liabilities",
            "E": "Total Sales / Total Assets"
        }

        if val >= r["healthy_threshold"]:
            status_p = Paragraph("<font color='#059669'><b>Healthy</b></font>", table_cell_bold)
        elif val > r["danger_threshold"]:
            status_p = Paragraph("<font color='#d97706'><b>Caution</b></font>", table_cell_bold)
        else:
            status_p = Paragraph("<font color='#dc2626'><b>Weak</b></font>", table_cell_bold)

        ratio_table_data.append([
            Paragraph(f"<b>Ratio {k}</b>", table_cell_bold),
            Paragraph(r["short_name"], table_cell_style),
            Paragraph(formula_map.get(k, ""), table_cell_style),
            Paragraph(f"{val:.3f}", table_cell_style),
            Paragraph(f"x {weight}", table_cell_style),
            Paragraph(f"<b>+{contrib:.2f}</b>", table_cell_bold),
            status_p
        ])

    ratio_table = Table(ratio_table_data, colWidths=[45, 120, 140, 55, 45, 75, 60])
    ratio_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('ALIGN', (3, 0), (5, -1), 'CENTER'),
    ]))
    story.append(ratio_table)
    story.append(Spacer(1, 6))

    # 5. Two Columns: Historical Trajectory & Sector Benchmarking
    col1_content = [Paragraph("<b>Historical Multi-Year Trajectory</b>", section_heading)]
    
    hist_table_data = [
        [
            Paragraph("Year", table_header_style),
            Paragraph("Z-Score", table_header_style),
            Paragraph("Zone", table_header_style),
            Paragraph("YoY Change", table_header_style)
        ]
    ]
    for h in sorted(historical_scores, key=lambda x: x["year"]):
        chg = h.get("yoy_change", 0.0)
        chg_str = f"+{chg:.2f}" if chg > 0 else f"{chg:.2f}" if chg < 0 else "-"
        hist_table_data.append([
            Paragraph(str(h["year"]), table_cell_style),
            Paragraph(f"<b>{h['z_score']:.2f}</b>", table_cell_bold),
            Paragraph(h["zone"].replace(" Zone", ""), table_cell_style),
            Paragraph(chg_str, table_cell_style)
        ])
    
    hist_table = Table(hist_table_data, colWidths=[45, 55, 75, 65])
    hist_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f8fafc')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    col1_content.append(hist_table)

    col2_content = [
        Paragraph("<b>Sector Peer Benchmarking</b>", section_heading),
        Paragraph(f"• Sector: <b>{sector}</b>", body_style),
        Paragraph(f"• Sector Average Z: <b>{sector_benchmark.get('sector_avg_z', 0.0):.2f}</b> | Median: <b>{sector_benchmark.get('sector_median_z', 0.0):.2f}</b>", body_style),
        Paragraph(f"• Relative Gap: <b>{'+' if not sector_benchmark.get('is_below_avg') else ''}{-sector_benchmark.get('gap_to_avg', 0.0):.2f} pts</b> vs Sector Mean", body_style),
    ]
    top_p = sector_benchmark.get("top_peer")
    if top_p:
        col2_content.append(Paragraph(f"• Top Sector Peer: <b>{top_p.get('name')}</b> ({top_p.get('ticker')}) - Z = {top_p.get('latest_z_score'):.2f}", body_style))
    
    col2_content.append(Paragraph(f"• <i>{sector_benchmark.get('suggestion', '')}</i>", subtitle_style))

    two_col_table = Table([[col1_content, col2_content]], colWidths=[250, 290])
    two_col_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(two_col_table)
    story.append(Spacer(1, 6))

    # 6. "What to Watch" & Priority Recommendations
    story.append(Paragraph("<b>Priority Recommendations & What to Watch</b>", section_heading))
    
    watch_items = diagnostic_summary.get("what_to_watch", [])
    if not watch_items:
        watch_items = ["Maintain current balance sheet health and debt discipline."]

    rec_table_data = []
    for idx, item in enumerate(watch_items, 1):
        rec_table_data.append([
            Paragraph(f"<b>#{idx}</b>", table_cell_bold),
            Paragraph(item, body_style)
        ])

    rec_table = Table(rec_table_data, colWidths=[25, 515])
    rec_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
        ('BOX', (0, 0), (-1, -1), 0.8, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
    ]))
    story.append(rec_table)
    story.append(Spacer(1, 5))

    # Footer note
    footer_text = Paragraph(
        "<i>Altman Z-Score Model evaluates default probability: Z &gt; 2.99 Safe, 1.81 - 2.99 Grey, Z &lt; 1.81 Distress. "
        "Intended for diagnostic and educational analysis.</i>",
        subtitle_style
    )
    story.append(footer_text)

    # Build document
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
