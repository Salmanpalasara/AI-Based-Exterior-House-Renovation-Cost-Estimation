from datetime import datetime, timezone
from pathlib import Path
from PIL import Image as PILImage
from reportlab.graphics.charts.barcharts import HorizontalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from app.config import settings
from app.models.assignment import MaterialAssignment
from app.models.estimate import Estimate, RedesignVersion
from app.models.material import Material
from app.models.project import Project
from app.models.region import Region
from app.services.cost_service import generate_project_estimate, get_latest_estimate

PRIMARY = colors.HexColor("#1E3A5F")
ACCENT = colors.HexColor("#C26D3A")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
WARN_BG = colors.HexColor("#FEF3C7")
WARN_BORDER = colors.HexColor("#D97706")


def _fmt_rs(value: float) -> str:
    return f"Rs. {value:,.2f}"


def _resolve_disk_image(url_path: str | None) -> Path | None:
    if not url_path:
        return None
    name = Path(url_path).name
    if "/uploads/" in url_path:
        p = settings.UPLOAD_DIR / name
        return p if p.exists() else None
    if "/previews/" in url_path:
        p = settings.PREVIEWS_DIR / name
        return p if p.exists() else None
    p = Path(url_path)
    return p if p.exists() else None


def _fit_image(path: Path, max_w: float, max_h: float) -> Image:
    with PILImage.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / max(iw, 1), max_h / max(ih, 1))
    return Image(str(path), width=iw * ratio, height=ih * ratio)


def _header_footer(canvas, doc, project_name: str):
    canvas.saveState()
    width, height = A4
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    canvas.drawString(0.6 * inch, 0.42 * inch, f"AI Exterior Renovation & Cost Estimation — {project_name}")
    canvas.drawRightString(width - 0.6 * inch, 0.42 * inch, f"Page {doc.page} of 5")
    canvas.setStrokeColor(BORDER)
    canvas.line(0.6 * inch, 0.56 * inch, width - 0.6 * inch, 0.56 * inch)
    canvas.restoreState()


def generate_pdf_report(
    db: Session,
    project: Project,
    design_version: int | None = None,
) -> Path:
    version = design_version or project.active_design_version or 1
    estimate = get_latest_estimate(db, project.id, version)

    # Use stored estimate results; if none exists yet but assignments exist, run the exact cost service
    if not estimate:
        asgn_count = (
            db.query(MaterialAssignment)
            .filter(
                MaterialAssignment.project_id == project.id,
                MaterialAssignment.design_version == version,
            )
            .count()
        )
        if asgn_count > 0:
            estimate = generate_project_estimate(db, project, design_version=version)

    details = estimate.calculation_details if estimate else {
        "design_version": version,
        "design_name": f"Design {version}",
        "area_summary": {},
        "category_breakdown": [],
        "line_items": [],
        "totals": {"material_cost": 0.0, "labour_cost": 0.0, "grand_total": 0.0},
    }

    redesign = (
        db.query(RedesignVersion)
        .filter(
            RedesignVersion.project_id == project.id,
            RedesignVersion.design_version == version,
        )
        .order_by(RedesignVersion.created_at.desc(), RedesignVersion.id.desc())
        .first()
    )
    orig_path = _resolve_disk_image(project.original_image_path)
    redesigned_path = _resolve_disk_image(
        redesign.image_path if redesign else project.redesigned_image_path
    )

    out_path = settings.REPORTS_DIR / f"project_{project.id}_design_{version}_report.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.72 * inch,
        title=f"{project.project_name} - Renovation Report",
    )
    usable_w = A4[0] - 1.2 * inch

    styles = getSampleStyleSheet()
    title_s = ParagraphStyle("TitleS", parent=styles["Heading1"], fontSize=22, textColor=PRIMARY, spaceAfter=6, leading=26)
    subtitle_s = ParagraphStyle("SubS", parent=styles["Normal"], fontSize=11, textColor=SLATE, spaceAfter=14)
    h2_s = ParagraphStyle("H2S", parent=styles["Heading2"], fontSize=15, textColor=PRIMARY, spaceBefore=6, spaceAfter=8)
    h3_s = ParagraphStyle("H3S", parent=styles["Heading3"], fontSize=11, textColor=PRIMARY, spaceBefore=10, spaceAfter=4)
    body_s = ParagraphStyle("BodyS", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#1E293B"), leading=14)
    small_s = ParagraphStyle("SmallS", parent=styles["Normal"], fontSize=8, textColor=SLATE, leading=11)
    cell_s = ParagraphStyle("CellS", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#1E293B"), leading=10)
    cell_bold = ParagraphStyle("CellB", parent=cell_s, fontName="Helvetica-Bold")
    warn_s = ParagraphStyle("WarnS", parent=body_s, fontSize=8.8, textColor=colors.HexColor("#78350F"), leading=13)

    now_str = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")
    story = []

    # ==================== PAGE 1: PROJECT OVERVIEW ====================
    banner = Table(
        [[Paragraph(
            "<font color='white' size='10'><b>RENOVATION PLANNING REPORT</b></font><br/>"
            "<font color='white' size='18'><b>AI-Based Exterior House Renovation &amp; Cost Estimation System</b></font>",
            ParagraphStyle("Banner", leading=24, leftIndent=6),
        )]],
        colWidths=[usable_w],
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
        ("TOPPADDING", (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
    ]))
    story.append(banner)
    story.append(Spacer(1, 18))

    story.append(Paragraph("Project Overview", h2_s))
    meta_rows = [
        ["Project Name", project.project_name],
        ["Project ID", f"#{project.id}"],
        ["Report Generated", now_str],
        ["Design Version", details.get("design_name", f"Design {version}")],
        ["Project Status", project.project_status.replace("_", " ").title()],
        ["Estimated Grand Total", _fmt_rs(details.get("totals", {}).get("grand_total", 0.0))],
    ]
    if project.description:
        meta_rows.append(["Project Notes", project.description])
    meta_tbl = Table(
        [[Paragraph(f"<b>{k}</b>", cell_s), Paragraph(str(v), cell_s)] for k, v in meta_rows],
        colWidths=[1.9 * inch, usable_w - 1.9 * inch],
    )
    meta_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(meta_tbl)
    story.append(Spacer(1, 16))

    story.append(Paragraph("Original House Exterior Photograph", h3_s))
    if orig_path:
        story.append(_fit_image(orig_path, usable_w, 4.3 * inch))
        dims = f"{project.image_width} × {project.image_height} px" if project.image_width else "Uploaded image"
        rating = (project.image_quality or {}).get("quality_rating", "N/A").replace("_", " ").title()
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"Source image metadata: {dims} | Image quality rating: {rating}", small_s))
    else:
        story.append(Paragraph("No original photograph was uploaded for this project.", body_s))

    story.append(Spacer(1, 14))
    note_tbl = Table(
        [[Paragraph(
            "<b>Advisory Notice:</b> This document presents conceptual renovation visuals and approximate cost estimates "
            "prepared for preliminary homeowner planning. All prices default to editable sample rates unless replaced with "
            "verified contractor quotations.",
            warn_s,
        )]],
        colWidths=[usable_w],
    )
    note_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
        ("BOX", (0, 0), (-1, -1), 0.8, WARN_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(note_tbl)

    # ==================== PAGE 2: REDESIGNED PREVIEW ====================
    story.append(PageBreak())
    story.append(Paragraph("Redesigned Exterior Preview", h2_s))
    method_label = (
        "AI-Based Image-to-Image Conceptual Preview"
        if (redesign and redesign.method == "ai_inpainting")
        else "Mask-Based Material Overlay (Luminance-Preserving Visual Approximation)"
    )
    story.append(Paragraph(
        f"<b>Design:</b> {details.get('design_name', f'Design {version}')} &nbsp;|&nbsp; <b>Method:</b> {method_label}",
        subtitle_s,
    ))

    if redesigned_path:
        story.append(Paragraph("Redesigned Preview", h3_s))
        story.append(_fit_image(redesigned_path, usable_w, 3.35 * inch))
        story.append(Spacer(1, 10))
    else:
        story.append(Paragraph("No redesigned preview image has been generated yet for this design version.", body_s))
        story.append(Spacer(1, 10))

    if orig_path and redesigned_path:
        story.append(Paragraph("Before &amp; After Comparison", h3_s))
        half_w = (usable_w - 0.2 * inch) / 2
        comp_tbl = Table(
            [
                [Paragraph("<b>BEFORE (Original)</b>", cell_bold), Paragraph("<b>AFTER (Redesigned)</b>", cell_bold)],
                [_fit_image(orig_path, half_w, 2.0 * inch), _fit_image(redesigned_path, half_w, 2.0 * inch)],
            ],
            colWidths=[half_w + 0.1 * inch, half_w + 0.1 * inch],
        )
        comp_tbl.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(comp_tbl)
        story.append(Spacer(1, 10))

    story.append(Paragraph("Selected Material Summary", h3_s))
    asgn_rows = (
        db.query(MaterialAssignment, Region, Material)
        .join(Region, MaterialAssignment.region_id == Region.id)
        .join(Material, MaterialAssignment.material_id == Material.id)
        .filter(
            MaterialAssignment.project_id == project.id,
            MaterialAssignment.design_version == version,
        )
        .order_by(Region.id.asc())
        .all()
    )
    if asgn_rows:
        mat_data = [[
            Paragraph("<b>Building Section</b>", cell_s),
            Paragraph("<b>Type</b>", cell_s),
            Paragraph("<b>Assigned Material</b>", cell_s),
            Paragraph("<b>Category</b>", cell_s),
            Paragraph("<b>Source</b>", cell_s),
        ]]
        for _a, r, m in asgn_rows:
            mat_data.append([
                Paragraph(r.label, cell_s),
                Paragraph(r.region_type.replace("_", " ").title(), cell_s),
                Paragraph(m.material_name, cell_s),
                Paragraph(m.category, cell_s),
                Paragraph(r.source_type.replace("_", " ").title(), cell_s),
            ])
        mt = Table(mat_data, colWidths=[1.35 * inch, 1.0 * inch, 1.85 * inch, 1.25 * inch, usable_w - 5.45 * inch], repeatRows=1)
        mt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(mt)
    else:
        story.append(Paragraph("No materials assigned for this design version.", body_s))

    # ==================== PAGE 3: AREA & QUANTITY ESTIMATION ====================
    story.append(PageBreak())
    story.append(Paragraph("Surface Area &amp; Material Quantity Estimation", h2_s))
    area_sum = details.get("area_summary", {})

    story.append(Paragraph("Estimated Surface Areas Summary", h3_s))
    area_rows = [
        ("Main Wall Net Area", f"{area_sum.get('wall_area_sqft', 0.0):,.2f} sq.ft"),
        ("Balcony Wall Area", f"{area_sum.get('balcony_area_sqft', 0.0):,.2f} sq.ft"),
        ("Pillar Surface Area", f"{area_sum.get('pillar_area_sqft', 0.0):,.2f} sq.ft"),
        ("Parapet Wall Area", f"{area_sum.get('parapet_area_sqft', 0.0):,.2f} sq.ft"),
        ("Total Cladding / Panel Area", f"{area_sum.get('cladding_area_sqft', 0.0):,.2f} sq.ft"),
        ("Railing Length", f"{area_sum.get('railing_length_ft', 0.0):,.2f} running ft"),
        ("Openings Subtracted (Doors/Windows)", f"{area_sum.get('openings_subtracted_sqft', 0.0):,.2f} sq.ft"),
    ]
    at_data = [[Paragraph(f"<b>{k}</b>", cell_s), Paragraph(v, cell_s)] for k, v in area_rows]
    at = Table(at_data, colWidths=[3.0 * inch, usable_w - 3.0 * inch])
    at.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(at)
    story.append(Spacer(1, 14))

    story.append(Paragraph("Required Material Quantities &amp; Wastage", h3_s))
    line_items = details.get("line_items", [])
    if line_items:
        q_data = [[
            Paragraph("<b>Section</b>", cell_s),
            Paragraph("<b>Material</b>", cell_s),
            Paragraph("<b>Net Measure</b>", cell_s),
            Paragraph("<b>Base Qty</b>", cell_s),
            Paragraph("<b>Wastage</b>", cell_s),
            Paragraph("<b>Final Qty</b>", cell_s),
            Paragraph("<b>Basis</b>", cell_s),
        ]]
        for item in line_items:
            q_data.append([
                Paragraph(item["region_label"], cell_s),
                Paragraph(item["material_name"], cell_s),
                Paragraph(f"{item['measure_value']:,.2f} {item['measure_unit']}", cell_s),
                Paragraph(f"{item['base_quantity']:,.2f} {item['quantity_unit']}", cell_s),
                Paragraph(f"{item['wastage_percentage']:.0f}% (+{item['wastage_quantity']:,.2f})", cell_s),
                Paragraph(f"<b>{item['required_quantity']:,.2f} {item['quantity_unit']}</b>", cell_s),
                Paragraph(item["confidence_label"], cell_s),
            ])
        qt = Table(
            q_data,
            colWidths=[1.05 * inch, 1.45 * inch, 0.92 * inch, 0.85 * inch, 0.85 * inch, 0.95 * inch, usable_w - 6.07 * inch],
            repeatRows=1,
        )
        qt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(qt)
        story.append(Spacer(1, 10))
        story.append(Paragraph("Calculation Formulas Applied:", h3_s))
        for item in line_items:
            story.append(Paragraph(
                f"• <b>{item['region_label']} ({item['material_name']}):</b> {item['formula']}",
                small_s,
            ))
    else:
        story.append(Paragraph("No quantity calculations available yet.", body_s))

    # ==================== PAGE 4: COST ESTIMATION ====================
    story.append(PageBreak())
    story.append(Paragraph("Renovation Cost Estimation", h2_s))
    story.append(Paragraph(
        details.get("rate_notice", "Rates shown are configurable sample rates unless verified with contractors."),
        subtitle_s,
    ))

    if line_items:
        c_data = [[
            Paragraph("<b>Section &amp; Material</b>", cell_s),
            Paragraph("<b>Qty</b>", cell_s),
            Paragraph("<b>Mat. Rate</b>", cell_s),
            Paragraph("<b>Mat. Cost</b>", cell_s),
            Paragraph("<b>Lab. Rate</b>", cell_s),
            Paragraph("<b>Lab. Cost</b>", cell_s),
            Paragraph("<b>Total</b>", cell_s),
        ]]
        for item in line_items:
            lab_tag = "qty" if item["labour_method"] == "quantity" else "sq.ft"
            c_data.append([
                Paragraph(f"<b>{item['region_label']}</b><br/>{item['material_name']}", cell_s),
                Paragraph(f"{item['required_quantity']:,.2f} {item['quantity_unit']}", cell_s),
                Paragraph(_fmt_rs(item["material_rate"]), cell_s),
                Paragraph(_fmt_rs(item["material_cost"]), cell_s),
                Paragraph(f"{_fmt_rs(item['labour_rate'])}/{lab_tag}", cell_s),
                Paragraph(_fmt_rs(item["labour_cost"]), cell_s),
                Paragraph(f"<b>{_fmt_rs(item['total_cost'])}</b>", cell_s),
            ])
        totals = details.get("totals", {})
        c_data.append([
            Paragraph("<b>GRAND TOTAL</b>", cell_s),
            "",
            "",
            Paragraph(f"<b>{_fmt_rs(totals.get('material_cost', 0.0))}</b>", cell_s),
            "",
            Paragraph(f"<b>{_fmt_rs(totals.get('labour_cost', 0.0))}</b>", cell_s),
            Paragraph(f"<b>{_fmt_rs(totals.get('grand_total', 0.0))}</b>", cell_s),
        ])
        ct = Table(
            c_data,
            colWidths=[1.85 * inch, 0.85 * inch, 0.8 * inch, 0.9 * inch, 0.85 * inch, 0.88 * inch, usable_w - 6.13 * inch],
            repeatRows=1,
        )
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, LIGHT_BG]),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(ct)
        story.append(Spacer(1, 16))

        # Category-wise summary bar chart
        cats = details.get("category_breakdown", [])
        if cats:
            story.append(Paragraph("Category-Wise Cost Distribution (INR)", h3_s))
            chart_h = max(140, 34 * len(cats) + 55)
            d = Drawing(usable_w, chart_h)
            bc = HorizontalBarChart()
            bc.x = 135
            bc.y = 25
            bc.height = chart_h - 45
            bc.width = usable_w - 165
            bc.data = [[c["total_cost"] for c in cats]]
            bc.categoryAxis.categoryNames = [c["category"] for c in cats]
            bc.categoryAxis.labels.fontSize = 8
            bc.valueAxis.valueMin = 0
            bc.valueAxis.labels.fontSize = 7.5
            bc.bars[0].fillColor = ACCENT
            d.add(bc)
            story.append(d)
    else:
        story.append(Paragraph("No cost estimate items available yet.", body_s))

    # ==================== PAGE 5: ASSUMPTIONS & LIMITATIONS ====================
    story.append(PageBreak())
    story.append(Paragraph("Assumptions, Methodology &amp; Limitations", h2_s))

    sections = [
        ("1. Measurement &amp; Single-Image Limitations",
         "A photograph is a 2D projection of a 3D building. Pixel dimensions alone cannot determine true real-world "
         "lengths, balcony depth, wall thickness, or hidden surfaces. Perspective distortion and lens curvature may cause "
         "measurement variance between planes at different distances from the camera. Where no tape measurement or "
         "reference scale is supplied, labeled default residential assumptions are used."),
        ("2. Visual Preview Disclaimer",
         "Mask-based material overlays blend color and texture over selected regions while preserving original lighting "
         "and shadows; pixels outside user-selected regions remain untouched. Optional AI image-to-image previews are "
         "conceptual visualizations and may subtly alter window proportions or details. Neither visualization is a "
         "construction-ready architectural drawing."),
        ("3. Sample Material &amp; Labour Rates",
         "All initial catalog prices, coverage rates, wastage percentages, and labour rates are configurable sample values "
         "provided for estimation demonstration. Actual renovation costs depend on brand selection, site condition, "
         "scaffolding, primer/putty requirements, transportation, taxes, and local contractor quotations."),
        ("4. Quantity &amp; Wastage Methodology",
         "Exterior paint follows ((Net Area × Coats) / Coverage) × (1 + Wastage%). Tiles divide area by single-tile area, "
         "apply wastage, and round up to whole tiles. Stone cladding, textures, and decorative panels apply wastage "
         "directly to measured net surface area. Railings are estimated by running foot."),
        ("5. Advisory Scope",
         "This report is strictly advisory for preliminary residential exterior renovation planning. It does not cover "
         "structural engineering checks, interior design, waterproofing certification, municipal approvals, or legally "
         "binding contractor quotations."),
    ]
    for title, text in sections:
        story.append(Paragraph(title, h3_s))
        story.append(Paragraph(text, body_s))
        story.append(Spacer(1, 6))

    story.append(Spacer(1, 14))
    ref_scale = project.reference_scale
    if ref_scale:
        story.append(Paragraph("Reference Scale Recorded for This Project", h3_s))
        story.append(Paragraph(
            f"{ref_scale.get('summary', 'Custom reference scale')} "
            f"({'Assumption-based' if ref_scale.get('is_assumption') else 'User-provided reference'})",
            body_s,
        ))

    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Generated by AI-Based Exterior House Renovation &amp; Cost Estimation System. "
        "Please verify all site measurements and contractor quotes prior to purchasing materials.",
        small_s,
    ))

    doc.build(
        story,
        onFirstPage=lambda c, d: _header_footer(c, d, project.project_name),
        onLaterPages=lambda c, d: _header_footer(c, d, project.project_name),
    )
    return out_path
