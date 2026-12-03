"""Make .docx and .pdf copies of the demo resume (work plan story W5).

    python demo/make_demo_files.py

Writes demo/jordan_lee_resume.docx and demo/jordan_lee_resume.pdf from
demo/jordan_lee_resume.txt, laid out like an ordinary student resume, so the
demo can show that Word and PDF uploads work.

Use the copies with a real API key. In stand-in mode only the .txt matches the
recorded replies: Word and PDF extraction drop the blank lines, so the text sent
to the model differs and the stand-in has no reply for it.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt
from fpdf import FPDF

HERE = Path(__file__).parent
SOURCE = HERE / "jordan_lee_resume.txt"


def _lines() -> list[str]:
    return SOURCE.read_text(encoding="utf-8").splitlines()


def _is_heading(line: str) -> bool:
    return line.isupper() and len(line) > 2


def make_docx(path: Path) -> None:
    lines = _lines()
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    name, contact, *rest = lines
    title = doc.add_paragraph()
    run = title.add_run(name)
    run.bold = True
    run.font.size = Pt(18)
    doc.add_paragraph(contact)
    for line in rest:
        if not line.strip():
            continue
        if _is_heading(line):
            heading = doc.add_paragraph()
            heading.paragraph_format.space_before = Pt(10)
            r = heading.add_run(line)
            r.bold = True
        elif line.startswith("- "):
            doc.add_paragraph(line[2:], style="List Bullet")
        else:
            doc.add_paragraph(line)
    doc.save(path)


def make_pdf(path: Path) -> None:
    lines = _lines()
    pdf = FPDF(unit="pt", format="Letter")  # sizes below are in points
    pdf.set_margins(54, 54, 54)
    pdf.add_page()
    name, contact, *rest = lines
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 24, name, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 16, contact, new_x="LMARGIN", new_y="NEXT")
    for line in rest:
        if not line.strip():
            continue
        if _is_heading(line):
            pdf.ln(8)
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(0, 16, line, new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 11)
        elif line.startswith("- "):
            pdf.cell(14, 15, "-")
            pdf.multi_cell(0, 15, line[2:], new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.multi_cell(0, 15, line, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(path))


if __name__ == "__main__":
    make_docx(HERE / "jordan_lee_resume.docx")
    make_pdf(HERE / "jordan_lee_resume.pdf")
    print("Wrote jordan_lee_resume.docx and jordan_lee_resume.pdf in", HERE)
