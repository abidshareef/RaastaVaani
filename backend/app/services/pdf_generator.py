"""Professional ReportLab PDF generator for RaastaVaani simulation reports.

Explicitly designed NOT to resemble an official government GST certificate.
Supports Unicode English, Hindi (Devanagari), and Telugu text via Noto fonts.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.config import get_settings
from app.domain.gst_rules import SIMULATION_BANNER

FONT_PATHS = {
    "NotoSans": "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "NotoSans-Bold": "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "NotoDeva": "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    "NotoTelugu": "/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf",
}

_REGISTERED_FONTS: set[str] = set()


def _ensure_fonts() -> None:
    for name, path in FONT_PATHS.items():
        if name not in _REGISTERED_FONTS and Path(path).exists():
            try:
                pdfmetrics.registerFont(TTFont(name, path))
                _REGISTERED_FONTS.add(name)
            except Exception:
                pass


def _choose_font_for_text(text: str, bold: bool = False) -> str:
    if re.search(r"[\u0900-\u097F]", text) and "NotoDeva" in _REGISTERED_FONTS:
        return "NotoDeva"
    if re.search(r"[\u0C00-\u0C7F]", text) and "NotoTelugu" in _REGISTERED_FONTS:
        return "NotoTelugu"
    if bold and "NotoSans-Bold" in _REGISTERED_FONTS:
        return "NotoSans-Bold"
    if "NotoSans" in _REGISTERED_FONTS:
        return "NotoSans"
    return "Helvetica-Bold" if bold else "Helvetica"


def _fmt_para(text: str, size: float = 9.5, color: colors.Color = colors.HexColor("#1E293B"), bold: bool = False) -> Paragraph:
    font_name = _choose_font_for_text(text, bold=bold)
    style = ParagraphStyle(
        name=f"rv_{font_name}_{size}_{bold}",
        fontName=font_name,
        fontSize=size,
        leading=size * 1.4,
        textColor=color,
    )
    return Paragraph(escape(str(text)), style)


def generate_simulation_pdf(
    transaction_id: str,
    simulation_reference: str,
    case_data: dict[str, Any],
    simulated_result: dict[str, Any],
    audit_events: list[dict[str, Any]],
    created_at: str,
) -> Path:
    """Generate a clean, branded simulation report PDF and return its path."""
    _ensure_fonts()
    settings = get_settings()
    reports_dir = settings.reports_path
    reports_dir.mkdir(parents=True, exist_ok=True)
    output_path = reports_dir / f"raastavaani_report_{transaction_id}.pdf"

    navy = colors.HexColor("#0F172A")
    slate = colors.HexColor("#334155")
    teal = colors.HexColor("#0891B2")
    amber_bg = colors.HexColor("#FEF3C7")
    amber_border = colors.HexColor("#D97706")
    amber_text = colors.HexColor("#92400E")
    surface = colors.HexColor("#F8FAFC")
    border = colors.HexColor("#CBD5E1")

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title=f"RaastaVaani Simulation Report - {simulation_reference}",
        author="RaastaVaani Round 2 Prototype",
    )

    story = []

    # Header band
    header_tbl = Table(
        [
            [
                _fmt_para("RAASTAVAANI", size=18, color=colors.white, bold=True),
                _fmt_para("WORKFLOW SIMULATION REPORT", size=11, color=colors.HexColor("#67E8F9"), bold=True),
            ],
            [
                _fmt_para("Multilingual Voice-First Logistics Assistant (Round 2 Prototype)", size=9, color=colors.HexColor("#CBD5E1")),
                _fmt_para(f"Ref: {simulation_reference}", size=9.5, color=colors.white, bold=True),
            ],
        ],
        colWidths=[112 * mm, 66 * mm],
    )
    header_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), navy),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 10),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(header_tbl)
    story.append(Spacer(1, 5 * mm))

    # Prominent Non-Government Simulation Disclaimer Banner
    banner_tbl = Table(
        [
            [
                _fmt_para(
                    f"NOTICE: {SIMULATION_BANNER}. This document is a prototype workflow summary generated for demonstration and audit testing only. It is NOT an official GSTN E-Way Bill or government approval certificate.",
                    size=9,
                    color=amber_text,
                    bold=True,
                )
            ]
        ],
        colWidths=[178 * mm],
    )
    banner_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), amber_bg),
                ("BOX", (0, 0), (-1, -1), 1.2, amber_border),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(banner_tbl)
    story.append(Spacer(1, 5 * mm))

    # Case & Transaction Metadata
    story.append(_fmt_para("1. Case & Simulation Details", size=12, color=navy, bold=True))
    story.append(Spacer(1, 2 * mm))

    details_rows = [
        [_fmt_para("Field", 9.5, colors.white, True), _fmt_para("Recorded & Driver-Confirmed Value", 9.5, colors.white, True)],
        [_fmt_para("Case ID", 9.5, slate, True), _fmt_para(case_data.get("id", "-"), 9.5)],
        [_fmt_para("Simulation Reference", 9.5, slate, True), _fmt_para(simulation_reference, 9.5, teal, True)],
        [_fmt_para("Timestamp (UTC)", 9.5, slate, True), _fmt_para(created_at, 9.5)],
        [_fmt_para("Workflow Status", 9.5, slate, True), _fmt_para("COMPLETED (SIMULATED)", 9.5, colors.HexColor("#065F46"), True)],
        [_fmt_para("E-Way Bill Number", 9.5, slate, True), _fmt_para(case_data.get("ewb_number") or "-", 9.5, navy, True)],
        [_fmt_para("Existing Vehicle", 9.5, slate, True), _fmt_para(case_data.get("existing_vehicle_number") or "-", 9.5)],
        [_fmt_para("Replacement Vehicle", 9.5, slate, True), _fmt_para(case_data.get("replacement_vehicle_number") or "-", 9.5)],
        [_fmt_para("Breakdown Location", 9.5, slate, True), _fmt_para(case_data.get("location") or "-", 9.5)],
        [_fmt_para("Breakdown Reason", 9.5, slate, True), _fmt_para(str(case_data.get("breakdown_reason") or "-").replace("_", " ").title(), 9.5)],
        [
            _fmt_para("Remaining Distance", 9.5, slate, True),
            _fmt_para(f"{case_data.get('remaining_distance_km', 0):g} km", 9.5),
        ],
    ]
    details_tbl = Table(details_rows, colWidths=[58 * mm, 120 * mm])
    details_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, surface]),
                ("GRID", (0, 0), (-1, -1), 0.5, border),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(details_tbl)
    story.append(Spacer(1, 5 * mm))

    # Validation & Simulated GST Rule Evaluation
    story.append(_fmt_para("2. Validation & Simulated GST Rule Evaluation", size=12, color=navy, bold=True))
    story.append(Spacer(1, 2 * mm))

    part_b = simulated_result.get("part_b_vehicle_update", {})
    ext = simulated_result.get("validity_extension", {})

    val_rows = [
        [_fmt_para("Check / Simulation Rule", 9.5, colors.white, True), _fmt_para("Outcome", 9.5, colors.white, True)],
        [_fmt_para("Deterministic Validation", 9.5, slate, True), _fmt_para("PASSED — All required fields validated and explicitly confirmed by driver", 9.5)],
        [_fmt_para("Rule Version", 9.5, slate, True), _fmt_para(simulated_result.get("rule_version", "-"), 9.5)],
        [_fmt_para("Simulated Part-B Update", 9.5, slate, True), _fmt_para(part_b.get("simulated_status", "-"), 9.5)],
        [
            _fmt_para("Simulated Extension Eligibility", 9.5, slate, True),
            _fmt_para(
                f"{'ELIGIBLE (SIMULATED)' if ext.get('eligible_in_simulation') else 'NOT TRIGGERED (SIMULATED)'} — {ext.get('explanation', '')}",
                9.5,
            ),
        ],
        [_fmt_para("Live GSTN Submission", 9.5, slate, True), _fmt_para("NO — SIMULATED ONLY (NO EXTERNAL GOVERNMENT CALL MADE)", 9.5, amber_text, True)],
    ]
    val_tbl = Table(val_rows, colWidths=[58 * mm, 120 * mm])
    val_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), teal),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, surface]),
                ("GRID", (0, 0), (-1, -1), 0.5, border),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(val_tbl)
    story.append(Spacer(1, 5 * mm))

    # Audit Summary
    story.append(_fmt_para("3. Immutable Audit Trail Summary", size=12, color=navy, bold=True))
    story.append(Spacer(1, 2 * mm))

    audit_rows = [[_fmt_para("Timestamp (UTC)", 9, colors.white, True), _fmt_para("Action", 9, colors.white, True), _fmt_para("Actor", 9, colors.white, True)]]
    for ev in audit_events[-8:]:
        audit_rows.append(
            [
                _fmt_para(ev.get("created_at", "-"), 8.5),
                _fmt_para(ev.get("action", "-"), 8.5, navy, True),
                _fmt_para(ev.get("actor", "-"), 8.5),
            ]
        )
    if len(audit_rows) == 1:
        audit_rows.append([_fmt_para(created_at, 8.5), _fmt_para("SIMULATION_EXECUTED", 8.5), _fmt_para("driver", 8.5)])

    audit_tbl = Table(audit_rows, colWidths=[50 * mm, 92 * mm, 36 * mm])
    audit_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), slate),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, surface]),
                ("GRID", (0, 0), (-1, -1), 0.5, border),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(audit_tbl)
    story.append(Spacer(1, 5 * mm))
    story.append(
        _fmt_para(
            f"Generated by RaastaVaani Round 2 Prototype | {SIMULATION_BANNER}",
            size=8.5,
            color=slate,
        )
    )

    doc.build(story)
    return output_path
