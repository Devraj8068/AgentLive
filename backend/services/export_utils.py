"""
============================================================
export_utils.py -- Export Reports to PDF and Markdown
============================================================
Provides functions to save research reports as downloadable
PDF and Markdown files.

Dependencies:
  - fpdf2: Lightweight PDF generation library
============================================================
"""

import os
import re
from datetime import datetime
from fpdf import FPDF

from backend.common.paths import EXPORTS_DIR

# Output directory for exported files
_EXPORTS_DIR = os.path.join(
    str(EXPORTS_DIR)
)
os.makedirs(_EXPORTS_DIR, exist_ok=True)


def export_to_markdown(content: str, title: str = "Research Report") -> str:
    """
    Save a research report as a Markdown (.md) file.

    Args:
        content (str): The Markdown content of the report.
        title (str): Title for the filename.

    Returns:
        str: The file path of the saved Markdown file.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_title = re.sub(r'[^\w\-]', '_', title)[:60]
    filename = f"{timestamp}_{safe_title}.md"
    filepath = os.path.join(_EXPORTS_DIR, filename)

    # Add metadata header
    header = (
        f"---\n"
        f"title: {title}\n"
        f"date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"generator: AI Agent Browser\n"
        f"---\n\n"
    )

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(header + content)

    return filepath


def export_to_pdf(content: str, title: str = "Research Report") -> str:
    """
    Save a research report as a PDF file.

    Converts basic Markdown formatting (headings, bold, bullets)
    to styled PDF output using fpdf2.

    Args:
        content (str): The Markdown content of the report.
        title (str): Title for the PDF document and filename.

    Returns:
        str: The file path of the saved PDF file.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_title = re.sub(r'[^\w\-]', '_', title)[:60]
    filename = f"{timestamp}_{safe_title}.pdf"
    filepath = os.path.join(_EXPORTS_DIR, filename)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # ---- Title Page ----
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_text_color(15, 30, 60)
    pdf.cell(0, 20, title, new_x="LMARGIN", new_y="NEXT", align="C")

    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(100, 100, 100)
    date_str = datetime.now().strftime("%B %d, %Y at %H:%M")
    pdf.cell(0, 8, f"Generated on {date_str}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.cell(0, 6, "AI Agent Browser Research Report", new_x="LMARGIN", new_y="NEXT", align="C")

    # Separator line
    pdf.ln(8)
    pdf.set_draw_color(14, 140, 168)
    pdf.set_line_width(0.5)
    pdf.line(20, pdf.get_y(), pdf.w - 20, pdf.get_y())
    pdf.ln(10)

    # ---- Body Content ----
    _render_markdown_to_pdf(pdf, content)

    # ---- Footer on each page ----
    pdf.output(filepath)
    return filepath


def _render_markdown_to_pdf(pdf: FPDF, content: str):
    """
    Parse basic Markdown and render it to PDF with formatting.
    Handles: ## headings, ### subheadings, **bold**, - bullets, links.
    """
    lines = content.split("\n")

    for line in lines:
        stripped = line.strip()

        # Skip empty lines
        if not stripped:
            pdf.ln(4)
            continue

        # --- Heading 2: ## Title ---
        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            heading = _strip_markdown_inline(heading)
            pdf.ln(6)
            pdf.set_font("Helvetica", "B", 16)
            pdf.set_text_color(14, 100, 140)
            pdf.cell(0, 10, heading, new_x="LMARGIN", new_y="NEXT")
            # Underline
            pdf.set_draw_color(14, 140, 168)
            pdf.set_line_width(0.3)
            pdf.line(10, pdf.get_y(), pdf.w - 10, pdf.get_y())
            pdf.ln(3)
            continue

        # --- Heading 3: ### Subtitle ---
        if stripped.startswith("### "):
            heading = stripped[4:].strip()
            heading = _strip_markdown_inline(heading)
            pdf.ln(4)
            pdf.set_font("Helvetica", "B", 13)
            pdf.set_text_color(30, 60, 90)
            pdf.cell(0, 8, heading, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
            continue

        # --- Bullet points: - item or * item ---
        if stripped.startswith("- ") or stripped.startswith("* "):
            text = stripped[2:].strip()
            text = _strip_markdown_inline(text)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(30, 30, 30)
            # Indent bullet
            x_start = pdf.get_x()
            pdf.set_x(x_start + 6)
            pdf.cell(4, 6, chr(8226))  # bullet char
            pdf.multi_cell(0, 6, text)
            continue

        # --- Numbered list: 1. item ---
        num_match = re.match(r'^(\d+)\.\s+(.+)', stripped)
        if num_match:
            number = num_match.group(1)
            text = _strip_markdown_inline(num_match.group(2))
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(30, 30, 30)
            x_start = pdf.get_x()
            pdf.set_x(x_start + 6)
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(8, 6, f"{number}.")
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(0, 6, text)
            continue

        # --- Regular paragraph ---
        text = _strip_markdown_inline(stripped)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 30, 30)
        pdf.multi_cell(0, 6, text)


def _strip_markdown_inline(text: str) -> str:
    """
    Remove inline Markdown formatting that fpdf2 can't render:
    **bold**, *italic*, [links](url), `code`.
    """
    # Remove bold: **text** or __text__
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)

    # Remove italic: *text* or _text_
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'(?<!\w)_(.+?)_(?!\w)', r'\1', text)

    # Convert [text](url) links to "text (url)"
    text = re.sub(r'\[(.+?)\]\((.+?)\)', r'\1 (\2)', text)

    # Remove inline code backticks
    text = re.sub(r'`(.+?)`', r'\1', text)

    return text
