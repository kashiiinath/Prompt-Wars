from __future__ import annotations

import re
from fpdf import FPDF

from app.models import Deliverable, Mission, MissionTask


def _safe_text(text: str) -> str:
    """
    Normalize common Unicode punctuation/bullets to Latin-1 compatible equivalents
    so FPDF core fonts (Helvetica/Courier) never raise encoding errors.
    """
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2192": "->",
        "\u2713": "[OK]",
        "\u2714": "[OK]",
        "\u2717": "[X]",
        "\u00a0": " ",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _slug(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return s[:50] or "mission-plan"


class MissionPdfBuilder(FPDF):
    def header(self) -> None:
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 6, "Event & Execution Plan", align="R")
        self.ln(8)
        self.set_x(self.l_margin)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def add_section_heading(self, title: str) -> None:
        self.ln(4)
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(15, 23, 42)
        self.multi_cell(self.epw, 7, _safe_text(title))
        self.set_draw_color(139, 92, 246)
        self.line(self.l_margin, self.get_y() + 1, self.w - self.r_margin, self.get_y() + 1)
        self.ln(4)
        self.set_x(self.l_margin)

    def add_body_markdown(self, content: str) -> None:
        for raw_line in content.splitlines():
            self.set_x(self.l_margin)
            line = raw_line.rstrip()
            if not line:
                self.ln(3)
                continue
            if line.startswith("### "):
                self.set_font("Helvetica", "B", 11)
                self.set_text_color(30, 41, 59)
                self.multi_cell(self.epw, 6, _safe_text(line[4:]))
            elif line.startswith("## "):
                self.set_font("Helvetica", "B", 12)
                self.set_text_color(15, 23, 42)
                self.multi_cell(self.epw, 6.5, _safe_text(line[3:]))
            elif line.startswith("# "):
                self.set_font("Helvetica", "B", 13)
                self.set_text_color(15, 23, 42)
                self.multi_cell(self.epw, 7, _safe_text(line[2:]))
            else:
                cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
                cleaned = re.sub(r"`(.*?)`", r"\1", cleaned)
                self.set_font("Helvetica", "", 10)
                self.set_text_color(51, 65, 85)
                self.multi_cell(self.epw, 5.5, _safe_text(cleaned))


def _clean_report_text(text: str) -> str:
    """Remove any residual AI agent names or internal jargon."""
    for banned in (
        "MISSION_COMMANDER",
        "MISSION COMMANDER",
        "ORACLE",
        "STRATEGIST",
        "NEXUS",
        "SENTINEL",
    ):
        text = re.sub(rf"\b{re.escape(banned)}\b", "Organizing Team", text, flags=re.IGNORECASE)
    return text


def build_mission_pdf(
    mission: Mission,
    tasks: list[MissionTask],
    deliverables: list[Deliverable],
) -> tuple[bytes, str]:
    pdf = MissionPdfBuilder()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Title
    clean_title = re.sub(r"^Mission:\s*", "", mission.title, flags=re.IGNORECASE).strip()
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(pdf.epw, 9, _safe_text(clean_title))
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(71, 85, 105)
    meta_lines = [
        f"Goal: {mission.objective}",
    ]
    if mission.deadline:
        meta_lines.append(f"Target Deadline: {mission.deadline}")
    if mission.constraints:
        meta_lines.append(f"Requirements & Constraints: {mission.constraints}")
    for ml in meta_lines:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 5.5, _safe_text(ml))

    # Final Report / Practical Guide
    if mission.finalReport:
        pdf.add_section_heading("Complete Guide & Requirements")
        pdf.add_body_markdown(_clean_report_text(mission.finalReport))

    # Action Plan & Steps (no AI agent names)
    if tasks:
        pdf.add_section_heading(f"Step-by-Step Action Plan ({len(tasks)} Steps)")
        for idx, t in enumerate(tasks, 1):
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(15, 23, 42)
            effort = f" (Est. {t.estimatedEffort})" if t.estimatedEffort else ""
            pdf.multi_cell(
                pdf.epw,
                5.5,
                _safe_text(f"{idx}. {t.title}{effort}"),
            )
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "", 9.5)
            pdf.set_text_color(71, 85, 105)
            pdf.multi_cell(pdf.epw, 5, _safe_text(_clean_report_text(t.description)))
            pdf.ln(2)

    # Deliverables (schedules, checklists, announcements, etc.)
    doc_deliverables = [d for d in deliverables if d.docType != "mission_report"]
    for d in doc_deliverables:
        pdf.add_section_heading(d.title)
        pdf.add_body_markdown(_clean_report_text(d.content))

    # Event Flow & Event Summary at the end of the PDF
    pdf.add_section_heading("Event Flow")
    if tasks:
        for idx, t in enumerate(tasks, 1):
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(51, 65, 85)
            pdf.multi_cell(pdf.epw, 5.5, _safe_text(f"Step {idx}: {t.title}"))
    else:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(51, 65, 85)
        pdf.multi_cell(pdf.epw, 5.5, _safe_text("1. Preparation & Setup -> 2. Registration & Outreach -> 3. Main Event Execution -> 4. Wrap-Up"))

    pdf.add_section_heading("Event Summary")
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(51, 65, 85)
    summary_text = (
        f"Event: {clean_title}\n"
        f"Objective: {mission.objective}\n"
        f"Total Action Steps Planned: {len(tasks)}\n"
        f"Included Documents & Schedules: {len(doc_deliverables)}\n"
        + (f"Target Date: {mission.deadline}\n" if mission.deadline else "")
    )
    pdf.multi_cell(pdf.epw, 5.5, _safe_text(summary_text))

    filename = f"{_slug(clean_title)}-plan.pdf"
    return bytes(pdf.output()), filename


def build_deliverable_pdf(deliverable: Deliverable) -> tuple[bytes, str]:
    pdf = MissionPdfBuilder()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    pdf.add_section_heading(deliverable.title)
    pdf.add_body_markdown(deliverable.content)
    base = deliverable.filename.rsplit(".", 1)[0]
    return bytes(pdf.output()), f"{_slug(base)}.pdf"
