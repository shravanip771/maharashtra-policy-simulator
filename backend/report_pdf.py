"""
Statistical PDF Report Generator for the Maharashtra Policy Simulator.

Generates a multi-page ReportLab PDF strictly from deterministic RiskReport
statistics and run scope metadata. Individual student personas, names,
profiles, inner monologues, and AI peer conversations are never included.
"""

from __future__ import annotations

import io
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.models import RiskReportDTO


BARRIER_LABELS: Dict[str, str] = {
    "not_aware": "Not Aware of Scheme",
    "distrust": "Institutional Distrust",
    "low_perceived_benefit": "Low Perceived Benefit",
    "documents_missing": "Documents Missing / Unready",
    "low_digital_literacy": "Low Digital Literacy (Portal Confidence)",
    "application_dropout": "Application Dropout (Started, Incomplete)",
    "other_or_unclassified": "Other / Unclassified",
}

DEFAULT_SCHEME_NAME = (
    "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulk Shishyavrutti Yojna"
)


def _format_barrier_name(key: Optional[str]) -> str:
    if not key:
        return "Unknown"
    return BARRIER_LABELS.get(key, str(key))


def _format_inr(val: Any) -> str:
    if val is None:
        return "INR 0"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return "INR 0"
    return f"INR {num:,.0f}"


def _format_pct(val: Any) -> str:
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.1f}%"
    except (TypeError, ValueError):
        return "N/A"


def _format_rate_pct(rate: Any) -> str:
    if rate is None:
        return "N/A"
    try:
        return f"{float(rate) * 100.0:.1f}%"
    except (TypeError, ValueError):
        return "N/A"


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    """Safely XML-escapes text and wraps it in a ReportLab Paragraph."""
    return Paragraph(escape(str(text if text is not None else "")), style)


def build_pdf_filename(is_statewide: bool, district_name: Optional[str]) -> str:
    """Builds a clean, deterministic PDF filename for download or email attachment."""
    if is_statewide:
        return "Maharashtra_Policy_Simulator_Statewide_Report.pdf"
    raw = (district_name or "District").strip()
    safe = re.sub(r"[^A-Za-z0-9]+", "_", raw).strip("_") or "District"
    return f"Maharashtra_Policy_Simulator_{safe}_Report.pdf"


def _resolve_scope_label(
    report: Dict[str, Any],
    is_statewide: bool,
    district_name: Optional[str],
) -> Tuple[str, Optional[str]]:
    district_analysis = report.get("district_analysis") or []
    if is_statewide:
        count = len(district_analysis) or 36
        return f"Maharashtra Statewide ({count} Districts)", None
    resolved_district = (
        (district_name or "").strip()
        or (district_analysis[0].get("district_name") if district_analysis else None)
        or "Selected District"
    )
    return f"{resolved_district} District", resolved_district


def _draw_page_chrome(canvas, doc, scope_label: str) -> None:
    """Draws consistent header/footer on content pages."""
    canvas.saveState()
    width, height = A4
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#475569"))
    canvas.drawString(
        18 * mm,
        height - 12 * mm,
        f"Maharashtra Policy Simulator | Statistical Risk Report | {scope_label}",
    )
    canvas.drawRightString(
        width - 18 * mm,
        12 * mm,
        f"Synthetic Simulation Output - Page {doc.page}",
    )
    canvas.restoreState()


def generate_risk_report_pdf(
    risk_report: RiskReportDTO | Dict[str, Any],
    *,
    is_statewide: bool = False,
    district_name: Optional[str] = None,
    scheme_name: Optional[str] = None,
    seed: Optional[int] = None,
    simulation_steps: Optional[int] = None,
) -> Tuple[bytes, str]:
    """
    Renders a statistical-only Pre-Launch Risk Report PDF and returns (pdf_bytes, filename).
    """
    report = (
        risk_report.model_dump()
        if isinstance(risk_report, RiskReportDTO)
        else dict(risk_report)
    )

    scope_label, resolved_district = _resolve_scope_label(
        report, is_statewide, district_name
    )
    filename = build_pdf_filename(is_statewide, resolved_district)
    resolved_scheme = (scheme_name or "").strip() or DEFAULT_SCHEME_NAME

    summary = report.get("summary") or {}
    methodology = report.get("methodology") or {}
    funnel = report.get("funnel") or []
    barriers = report.get("barriers") or {}
    prevalence = barriers.get("prevalence") or {}
    primary_bottlenecks = barriers.get("primary_bottlenecks") or {}
    district_analysis = report.get("district_analysis") or []
    demographic = report.get("demographic_analysis") or {}
    by_gender = demographic.get("by_gender") or {}
    by_income = demographic.get("by_income_band") or {}
    income_bands = by_income.get("bands") or {}
    rural_urban = demographic.get("rural_urban") or {}
    recommendations = report.get("recommendations") or []
    narrative = report.get("narrative")
    limitations = report.get("limitations") or []

    base_styles = getSampleStyleSheet()
    navy = colors.HexColor("#1E293B")
    terracotta = colors.HexColor("#B45309")
    slate = colors.HexColor("#475569")
    light_bg = colors.HexColor("#F8FAFC")
    border_col = colors.HexColor("#CBD5E1")

    cover_title = ParagraphStyle(
        "CoverTitle",
        parent=base_styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=28,
        textColor=navy,
        spaceAfter=10,
    )
    cover_sub = ParagraphStyle(
        "CoverSub",
        parent=base_styles["Normal"],
        fontName="Helvetica",
        fontSize=12,
        leading=17,
        textColor=slate,
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=base_styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=navy,
        spaceBefore=12,
        spaceAfter=6,
    )
    h3_style = ParagraphStyle(
        "SectionH3",
        parent=base_styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=navy,
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=base_styles["Normal"],
        fontName="Helvetica",
        fontSize=9.2,
        leading=13,
        textColor=navy,
        spaceAfter=5,
    )
    muted_style = ParagraphStyle(
        "MutedText",
        parent=base_styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=slate,
        spaceAfter=4,
    )
    cell_style = ParagraphStyle(
        "TableCell",
        parent=base_styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=10.5,
        textColor=navy,
    )
    cell_bold = ParagraphStyle(
        "TableCellBold",
        parent=cell_style,
        fontName="Helvetica-Bold",
    )
    header_cell = ParagraphStyle(
        "TableHeaderCell",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.white,
    )

    def _make_table(
        headers: List[str],
        rows: List[List[Any]],
        col_widths: List[float],
    ) -> Table:
        data = [[_p(h, header_cell) for h in headers]]
        for row in rows:
            formatted_row = [
                cell if isinstance(cell, Paragraph) else _p(cell, cell_style)
                for cell in row
            ]
            data.append(formatted_row)
        tbl = Table(data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), navy),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                    ("GRID", (0, 0), (-1, -1), 0.4, border_col),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return tbl

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Pre-Launch Risk Report - {scope_label}",
        author="Maharashtra Policy Simulator",
    )

    story: List[Any] = []
    avail_w = A4[0] - 36 * mm  # ~174 mm

    # --- 1. COVER PAGE ---
    story.append(Spacer(1, 18 * mm))
    story.append(_p("MAHARASHTRA POLICY SIMULATOR", ParagraphStyle(
        "Kicker",
        parent=body_style,
        fontName="Helvetica-Bold",
        fontSize=9.5,
        textColor=terracotta,
        spaceAfter=6,
    )))
    story.append(_p("Pre-Launch Statistical Risk Report", cover_title))
    story.append(_p(
        "Aggregate diagnostic breakdown of simulated scholarship eligibility, funnel drop-offs, "
        "implementation barriers, district risk comparisons, and policy interventions.",
        cover_sub,
    ))
    story.append(Spacer(1, 6 * mm))

    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    meta_rows = [
        [_p("Simulation Scope", cell_bold), _p(scope_label, cell_style)],
        [_p("Policy Scheme", cell_bold), _p(resolved_scheme, cell_style)],
        [_p("Cohort Size Evaluated", cell_bold), _p(summary.get("total_personas", 0), cell_style)],
        [_p("Simulation Steps", cell_bold), _p(simulation_steps if simulation_steps is not None else "Configured run", cell_style)],
        [_p("Random Seed", cell_bold), _p(seed if seed is not None else "Configured run", cell_style)],
        [_p("Report Type", cell_bold), _p("Statistical Summary Only (No individual personas or conversations)", cell_style)],
        [_p("Generated At", cell_bold), _p(generated_utc, cell_style)],
    ]
    story.append(_make_table(["Report Metadata", "Value"], meta_rows, [avail_w * 0.34, avail_w * 0.66]))
    story.append(Spacer(1, 10 * mm))

    disclaimer_text = methodology.get("disclaimer") or (
        "SIMULATED RESULTS DISCLAIMER: Generated from synthetic student persona simulations. "
        "These figures are exploratory simulated patterns, not real student survey findings or observed outcomes."
    )
    story.append(_p("Important Notice (Synthetic Simulation Results)", h3_style))
    story.append(_p(disclaimer_text, body_style))
    story.append(PageBreak())

    # --- 2. EXECUTIVE SUMMARY ---
    story.append(_p("1. Executive Summary and Key Statistics", h2_style))
    exec_rows = [
        ["Total Personas Evaluated", str(summary.get("total_personas", 0))],
        ["Eligible Students (DTE Criteria)", str(summary.get("eligible_count", 0))],
        ["Eligible Beneficiaries", str(summary.get("eligible_beneficiaries_count", 0))],
        ["Eligible Non-Beneficiaries", str(summary.get("eligible_non_beneficiaries_count", 0))],
        ["Eligible Uptake Rate", _format_pct(summary.get("eligible_uptake_percentage"))],
        ["Uptake Gap", _format_pct(summary.get("uptake_gap_percentage"))],
        ["Total Estimated Fee Relief", _format_inr(summary.get("total_estimated_fee_relief_inr"))],
        ["Realized Fee Relief", _format_inr(summary.get("realized_fee_relief_inr"))],
        ["Unrealized Fee Relief", _format_inr(summary.get("unrealized_fee_relief_inr"))],
    ]
    story.append(_make_table(["Indicator", "Simulated Value"], exec_rows, [avail_w * 0.62, avail_w * 0.38]))
    story.append(Spacer(1, 4 * mm))

    # --- 3. ELIGIBILITY-TO-BENEFIT FUNNEL ---
    story.append(_p("2. Eligibility-to-Benefit Funnel", h2_style))
    if methodology.get("funnel_note"):
        story.append(_p(methodology["funnel_note"], muted_style))
    if funnel:
        funnel_rows = []
        for idx, stage in enumerate(funnel):
            drop_val = stage.get("drop_off_from_previous", 0)
            if idx == 0:
                drop_label = "Baseline"
            elif isinstance(drop_val, (int, float)) and drop_val < 0:
                drop_label = f"{drop_val} (gain vs prior stage)"
            else:
                drop_label = f"-{drop_val} vs prior"
            funnel_rows.append([
                stage.get("label") or stage.get("stage") or f"Stage {idx + 1}",
                str(stage.get("count", 0)),
                _format_pct(stage.get("percentage_of_eligible")),
                drop_label,
            ])
        story.append(
            _make_table(
                ["Funnel Stage", "Count", "% of Eligible", "Change vs Prior Stage"],
                funnel_rows,
                [avail_w * 0.40, avail_w * 0.14, avail_w * 0.18, avail_w * 0.28],
            )
        )
    else:
        story.append(_p("No funnel data available for this simulation run.", muted_style))
    story.append(Spacer(1, 4 * mm))

    # --- 4. BARRIER TABLES ---
    story.append(_p("3. Barrier Analysis (Eligible Non-Beneficiaries Only)", h2_style))
    if barriers.get("note"):
        story.append(_p(barriers["note"], muted_style))

    story.append(_p("All Problems Students Face", h3_style))
    story.append(_p(
        "A student can face multiple problems, so they may appear in more than one category. "
        "Percentages can exceed 100%.",
        muted_style,
    ))
    if prevalence:
        prev_rows = [
            [
                _format_barrier_name(key),
                str((stats or {}).get("count", 0)),
                _format_pct((stats or {}).get("percentage_of_eligible_non_beneficiaries")),
                _format_pct((stats or {}).get("percentage_of_eligible")),
            ]
            for key, stats in prevalence.items()
        ]
        story.append(
            _make_table(
                ["Problem Category", "Count", "% of Non-Beneficiaries", "% of Eligible"],
                prev_rows,
                [avail_w * 0.44, avail_w * 0.14, avail_w * 0.22, avail_w * 0.20],
            )
        )
    else:
        story.append(_p("No overlapping problem counts recorded.", muted_style))

    story.append(Spacer(1, 3 * mm))
    story.append(_p("Main Problem Assigned to Each Student", h3_style))
    story.append(_p(
        "Each eligible student who did not receive benefits is counted under one main problem using "
        "the simulator's priority rules. This is a reporting classification, not proof of cause.",
        muted_style,
    ))
    if primary_bottlenecks:
        prim_rows = [
            [
                _format_barrier_name(key),
                str((stats or {}).get("count", 0)),
                _format_pct((stats or {}).get("percentage_of_eligible_non_beneficiaries")),
            ]
            for key, stats in primary_bottlenecks.items()
        ]
        story.append(
            _make_table(
                ["Main Problem", "Count", "% of Non-Beneficiaries"],
                prim_rows,
                [avail_w * 0.56, avail_w * 0.18, avail_w * 0.26],
            )
        )
    else:
        story.append(_p("No primary problem breakdown recorded.", muted_style))
    story.append(Spacer(1, 4 * mm))

    # --- 5. DISTRICT-WISE COMPARISON ---
    story.append(_p("4. District-Wise Comparison", h2_style))
    if district_analysis:
        dist_rows = []
        for d in district_analysis:
            has_meaningful = d.get("has_meaningful_uptake_rate") is not False and d.get("uptake_rate") is not None
            uptake_str = _format_rate_pct(d.get("uptake_rate")) if has_meaningful else "N/A (No eligible)"
            gap_str = _format_rate_pct(d.get("uptake_gap_rate")) if has_meaningful else "N/A"
            top_b = d.get("most_frequent_primary_barrier")
            dist_rows.append([
                d.get("district_name", ""),
                str(d.get("total_personas", 0)),
                str(d.get("eligible_count", 0)),
                str(d.get("beneficiaries_count", 0)),
                str(d.get("eligible_non_beneficiaries_count", 0)),
                uptake_str,
                gap_str,
                _format_barrier_name(top_b) if top_b else "None",
            ])
        story.append(
            _make_table(
                ["District", "Total", "Elig.", "Benef.", "Non-Ben.", "Uptake", "Gap", "Top Main Problem"],
                dist_rows,
                [
                    avail_w * 0.17,
                    avail_w * 0.08,
                    avail_w * 0.08,
                    avail_w * 0.09,
                    avail_w * 0.10,
                    avail_w * 0.13,
                    avail_w * 0.10,
                    avail_w * 0.25,
                ],
            )
        )
    else:
        story.append(_p("No district-wise comparison data available.", muted_style))
    story.append(Spacer(1, 4 * mm))

    # --- 6. DEMOGRAPHIC ANALYSIS ---
    story.append(_p("5. Demographic Analysis (Gender and Income)", h2_style))
    story.append(_p("By Gender", h3_style))
    if by_gender:
        gender_rows = [
            [
                g,
                str((stats or {}).get("eligible_count", 0)),
                str((stats or {}).get("beneficiaries_count", 0)),
                str((stats or {}).get("eligible_non_beneficiaries_count", 0)),
                _format_rate_pct((stats or {}).get("uptake_rate")) if (stats or {}).get("uptake_rate") is not None else "N/A",
            ]
            for g, stats in by_gender.items()
        ]
        story.append(
            _make_table(
                ["Gender", "Eligible", "Beneficiaries", "Non-Beneficiaries", "Uptake Rate"],
                gender_rows,
                [avail_w * 0.24, avail_w * 0.17, avail_w * 0.19, avail_w * 0.22, avail_w * 0.18],
            )
        )
    else:
        story.append(_p("No gender breakdown available.", muted_style))

    story.append(Spacer(1, 3 * mm))
    story.append(_p("By Statutory Income Band", h3_style))
    if by_income.get("policy_basis"):
        story.append(_p(by_income["policy_basis"], muted_style))
    if income_bands:
        income_rows = [
            [
                band,
                str((stats or {}).get("eligible_count", 0)),
                str((stats or {}).get("beneficiaries_count", 0)),
                _format_rate_pct((stats or {}).get("uptake_rate")) if (stats or {}).get("uptake_rate") is not None else "N/A",
            ]
            for band, stats in income_bands.items()
        ]
        story.append(
            _make_table(
                ["Income Band", "Eligible", "Beneficiaries", "Uptake Rate"],
                income_rows,
                [avail_w * 0.44, avail_w * 0.18, avail_w * 0.19, avail_w * 0.19],
            )
        )
    else:
        story.append(_p("No income-band breakdown available.", muted_style))

    story.append(Spacer(1, 2 * mm))
    ru_status = rural_urban.get("status", "UNAVAILABLE")
    ru_reason = rural_urban.get(
        "reason",
        "Individual rural/urban residence is unavailable in the current persona model.",
    )
    story.append(_p(f"Rural / Urban Analysis ({ru_status}): {ru_reason}", muted_style))
    story.append(Spacer(1, 4 * mm))

    # --- 7. SUGGESTED GOVERNMENT INTERVENTIONS ---
    story.append(_p("6. Suggested Government Interventions", h2_style))
    if recommendations:
        rec_rows = [
            [
                rec.get("title", ""),
                f"{rec.get('affected_eligible_non_beneficiaries', 0)} ({_format_pct(rec.get('percentage_of_eligible_non_beneficiaries'))})",
                rec.get("suggested_intervention", ""),
            ]
            for rec in recommendations
        ]
        story.append(
            _make_table(
                ["Intervention Area", "Affected Non-Beneficiaries", "Suggested Action"],
                rec_rows,
                [avail_w * 0.28, avail_w * 0.20, avail_w * 0.52],
            )
        )
    else:
        story.append(_p("No barrier-specific interventions triggered for this cohort.", muted_style))
    story.append(Spacer(1, 4 * mm))

    # --- 8. AI INTERPRETATION (ONLY IF AVAILABLE) ---
    if narrative:
        is_ai = bool(narrative.get("is_ai_generated"))
        heading = (
            "7. AI Interpretation (Simulated Results)"
            if is_ai
            else "7. Deterministic Summary Interpretation"
        )
        story.append(_p(heading, h2_style))
        if narrative.get("provider"):
            story.append(_p(f"Provider: {narrative['provider']}", muted_style))
        if narrative.get("epistemic_label"):
            story.append(_p(narrative["epistemic_label"], muted_style))
        if narrative.get("key_interpretation"):
            story.append(_p(narrative["key_interpretation"], body_style))
        major_risks = narrative.get("major_risks") or []
        if major_risks:
            story.append(_p("Major Risks", h3_style))
            for item in major_risks:
                story.append(_p(f"- {item}", body_style))
        actions = narrative.get("possible_government_actions") or []
        if actions:
            story.append(_p("Possible Government Actions", h3_style))
            for item in actions:
                story.append(_p(f"- {item}", body_style))
        story.append(Spacer(1, 4 * mm))
        lim_section_num = "8"
    else:
        lim_section_num = "7"

    # --- 9. METHODOLOGY AND LIMITATIONS ---
    story.append(_p(f"{lim_section_num}. Methodology and Limitations", h2_style))
    story.append(_p(disclaimer_text, body_style))
    if limitations:
        for lim in limitations:
            story.append(_p(f"- {lim}", body_style))
    else:
        story.append(_p("No additional limitations reported.", muted_style))

    doc.build(
        story,
        onFirstPage=lambda c, d: None,
        onLaterPages=lambda c, d: _draw_page_chrome(c, d, scope_label),
    )
    return buffer.getvalue(), filename
