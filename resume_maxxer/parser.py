"""Read an uploaded draft resume and split it into a structured Resume."""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader

from resume_maxxer import llm
from resume_maxxer.models import Contact, Education, Entry, Resume, Section

SUPPORTED_EXTENSIONS = ["docx", "pdf", "txt"]

SECTION_ALIASES = {
    "education": {"education", "academic background"},
    "experience": {
        "experience", "work experience", "professional experience",
        "employment", "work history", "relevant experience", "internships",
        "leadership", "leadership experience", "volunteer experience",
    },
    "projects": {"projects", "academic projects", "personal projects", "class projects"},
    "skills": {"skills", "technical skills", "skills and interests"},
}  # fmt: skip

# Headings kept as other_sections even when not written in capitals.
OTHER_HEADINGS = {
    "awards", "honors", "honors and awards", "awards and honors", "certifications",
    "certificates", "licenses and certifications", "activities", "extracurricular activities",
    "publications", "languages", "interests", "relevant coursework", "coursework",
    "involvement", "campus involvement", "achievements", "summary", "objective",
    "professional summary", "references",
}  # fmt: skip

_BULLET_RE = re.compile(r"^\s*(?:[•·▪●◦○*–—-]|\d+[.)])\s+")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE_RE = re.compile(r"(?:\+?1[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3}[\s.-]\d{4}")
_LINK_RE = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|io|dev|org|net|me)/\S+", re.IGNORECASE)
_MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)[a-z]*\.?"
_DATE_POINT = rf"(?:(?:{_MONTH}|Fall|Spring|Summer|Winter)\s+)?\d{{4}}"
_DATE_RE = re.compile(
    rf"{_DATE_POINT}(?:\s*(?:-|–|—|to)\s*(?:{_DATE_POINT}|Present|Current|Now))?", re.IGNORECASE
)
_TITLE_SPLIT_RE = re.compile(r"\s*(?:,|\||\t|\s[–—-]\s)\s*")


# --- text extraction ---------------------------------------------------


def _is_list_item(paragraph: Paragraph) -> bool:
    properties = paragraph._p.pPr
    numbered = properties is not None and properties.numPr is not None
    return numbered or (paragraph.style.name or "").startswith("List")


def _docx_lines(parent) -> list[str]:
    """Paragraph and table text in document order. Word list items get a
    bullet marker, since their bullet is formatting rather than text."""
    lines: list[str] = []
    for block in parent.iter_inner_content():
        if isinstance(block, Paragraph):
            text = block.text.strip()
            if text:
                lines.append(f"• {text}" if _is_list_item(block) else text)
        elif isinstance(block, Table):
            for row in block.rows:
                seen = set()
                for cell in row.cells:  # merged cells repeat; read each once
                    if cell._tc not in seen:
                        seen.add(cell._tc)
                        lines += _docx_lines(cell)
    return lines


# Limits so a huge or strange upload fails fast with a clear message (T8).
# A resume is a few thousand characters on one or two pages.
MAX_TEXT_CHARS = 100_000
MAX_PDF_PAGES = 10
MAX_DOCX_XML_BYTES = 20 * 1024 * 1024  # uncompressed word/document.xml

TOO_LONG = (
    "This file is too long to be a resume (over {limit}). Upload a resume of a few pages."
)


def _read_all(data) -> bytes:
    return data if isinstance(data, (bytes, bytearray)) else data.read()


def _check_length(text: str) -> str:
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError(TOO_LONG.format(limit=f"{MAX_TEXT_CHARS:,} characters"))
    return text


def _read_txt(data) -> str:
    # Read at most a little past the limit (4 bytes per character worst case).
    raw = data[: MAX_TEXT_CHARS * 4 + 1] if isinstance(data, (bytes, bytearray)) else data.read(MAX_TEXT_CHARS * 4 + 1)
    text = raw.decode("utf-8", errors="replace")
    # Windows (\r\n) and old Mac (\r) line endings read the same as \n, so the same
    # resume gives the same text on every machine (and matches stand-in replies).
    return _check_length(text.replace("\r\n", "\n").replace("\r", "\n"))


def _read_docx(data) -> str:
    import zipfile

    stream = BytesIO(data) if isinstance(data, (bytes, bytearray)) else data
    try:
        with zipfile.ZipFile(stream) as archive:
            size = archive.getinfo("word/document.xml").file_size
    except (zipfile.BadZipFile, KeyError) as error:
        raise ValueError("Could not read that Word file. Try saving it again as .docx.") from error
    if size > MAX_DOCX_XML_BYTES:
        raise ValueError(TOO_LONG.format(limit="20 MB of text"))
    stream.seek(0)
    return _check_length("\n".join(_docx_lines(Document(stream))))


# --- PDF columns (T2) ---

_GAP = 3  # spaces that separate two columns in layout-mode text


def _gutter(lines: list[str]) -> int | None:
    """Column where a two-column layout splits, or None for one column.

    Looks for a position that is blank (inside a run of at least _GAP spaces)
    in most lines while many lines have text on both sides of it.
    """
    lines = [line.rstrip() for line in lines if line.strip()]
    if len(lines) < 8:
        return None
    width = max(len(line) for line in lines)
    best, best_score = None, 0.0
    for column in range(int(width * 0.25), int(width * 0.75)):
        blank = both = 0
        for line in lines:
            window = line[max(column - 1, 0) : column + _GAP - 1]
            if len(line) <= column or not window.strip():
                blank += 1
                if line[:column].strip() and line[column:].strip():
                    both += 1
        if blank / len(lines) >= 0.9 and both / len(lines) >= 0.3:
            score = both / len(lines)
            if score > best_score:
                best, best_score = column, score
    return best


def _split_columns(page_text: str) -> str:
    lines = page_text.splitlines()
    column = _gutter(lines)
    if column is None:
        return page_text
    left = [line[:column].strip() for line in lines]
    right = [line[column:].strip() for line in lines]
    return "\n".join(part for part in left + right if part)


def _read_pdf(data) -> str:
    reader = PdfReader(BytesIO(data) if isinstance(data, (bytes, bytearray)) else data)
    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError(TOO_LONG.format(limit=f"{MAX_PDF_PAGES} pages"))
    texts = []
    for page in reader.pages:
        try:
            layout = page.extract_text(extraction_mode="layout") or ""
        except Exception:  # layout mode fails on some odd PDFs; plain mode still works
            layout = ""
        if layout and _gutter(layout.splitlines()) is not None:
            texts.append(_split_columns(layout))
        else:
            texts.append(page.extract_text() or "")
        _check_length("\n".join(texts))
    text = "\n".join(texts)
    if not text.strip():
        raise ValueError("No text found in this PDF. Scanned PDFs are not supported.")
    return text


def extract_text(filename: str, data) -> str:
    """Return the plain text of an uploaded resume file.

    `data` is the file's bytes or a binary file object (the API passes the
    upload's file so a huge file is not read into memory first). Raises
    ValueError with a message for the student when the file can't be used.
    """
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension == "txt":
        return _read_txt(data)
    if extension == "docx":
        return _read_docx(data)
    if extension == "pdf":
        return _read_pdf(data)
    raise ValueError(f"Unsupported file type: .{extension}")


# --- structure ---------------------------------------------------------


_OTHER = "other:"  # prefix for the key of a section kept as written


def _section_of(line: str) -> str | None:
    """Section key if the line is a heading, None for ordinary text.

    Known headings map to education/experience/projects/skills. Other headings
    (all caps, or a common one like "Awards") get the key "other:<Heading>",
    and their lines are kept in Resume.other_sections.
    """
    heading = line.strip().rstrip(":").strip()
    lowered = heading.lower()
    for section, aliases in SECTION_ALIASES.items():
        if lowered in aliases:
            return section
    if _BULLET_RE.match(line) or not heading:
        return None
    if lowered in OTHER_HEADINGS or (line.isupper() and len(line.split()) <= 4):
        return _OTHER + heading
    return None


def _split_dates(line: str) -> tuple[str, str]:
    match = _DATE_RE.search(line)
    if not match:
        return line.strip(), ""
    rest = (line[: match.start()] + line[match.end() :]).strip(" \t,|()-–—")
    return rest, match.group().strip()


def _parse_contact(lines: list[str]) -> Contact:
    contact = Contact(name=lines[0].strip() if lines else "")
    rest = " ".join(lines[1:])
    if email := _EMAIL_RE.search(rest):
        contact.email = email.group()
        rest = rest.replace(contact.email, " ")
    contact.links = [link.rstrip(".,|") for link in _LINK_RE.findall(rest)]
    for link in contact.links:
        rest = rest.replace(link, " ")
    if phone := _PHONE_RE.search(rest):
        contact.phone = phone.group().strip()
    return contact


def _parse_education(lines: list[str]) -> list[Education]:
    schools: list[Education] = []
    for line in lines:
        text = _BULLET_RE.sub("", line)
        rest, dates = _split_dates(text)
        if dates or not schools:
            schools.append(Education(school=rest, dates=dates))
        elif not schools[-1].degree:
            schools[-1].degree = text.strip()
        else:
            current = schools[-1]
            current.details = f"{current.details}; {text.strip()}" if current.details else text.strip()
    return schools


def _parse_entries(lines: list[str]) -> list[Entry]:
    entries: list[Entry] = []
    for line in lines:
        if _BULLET_RE.match(line):
            if not entries:
                entries.append(Entry())
            entries[-1].facts.append(_BULLET_RE.sub("", line).strip())
            continue
        rest, dates = _split_dates(line)
        if entries and not entries[-1].facts:
            # Second header line of the same entry (e.g. company under the role).
            current = entries[-1]
            current.organization = ", ".join(part for part in (current.organization, rest) if part)
            current.dates = current.dates or dates
            continue
        parts = _TITLE_SPLIT_RE.split(rest, maxsplit=1)
        organization = parts[1] if len(parts) > 1 else ""
        entries.append(Entry(title=parts[0], organization=organization, dates=dates))
    return entries


def _parse_skills(lines: list[str]) -> list[str]:
    skills: list[str] = []
    for line in lines:
        text = _BULLET_RE.sub("", line)
        if ":" in text:  # "Languages: Python, Java"
            text = text.split(":", 1)[1]
        skills += [skill.strip() for skill in re.split(r"[,;|]", text) if skill.strip()]
    return skills


def parse_resume_heuristic(text: str) -> Resume:
    """Rule-based parser: section headings, bullet markers, and dates.
    Works on conventionally laid-out resumes; needs no API key."""
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for line in text.splitlines():
        if not line.strip():
            continue
        section = _section_of(line.strip())
        if section is None:
            sections.setdefault(current, []).append(line.strip())
        else:
            current = section
    return Resume(
        contact=_parse_contact(sections["header"]),
        education=_parse_education(sections.get("education", [])),
        experience=_parse_entries(sections.get("experience", [])),
        projects=_parse_entries(sections.get("projects", [])),
        skills=_parse_skills(sections.get("skills", [])),
        other_sections=[
            Section(heading=_heading_case(key[len(_OTHER):]), lines=[_BULLET_RE.sub("", l).strip() for l in lines])
            for key, lines in sections.items()
            if key.startswith(_OTHER) and lines
        ],
    )


def _heading_case(heading: str) -> str:
    """ "HONORS AND AWARDS" -> "Honors and Awards"; leaves mixed case alone."""
    if not heading.isupper():
        return heading
    small = {"and", "of", "the", "in", "for", "&"}
    words = heading.lower().split()
    return " ".join(w if w in small and i else w.capitalize() for i, w in enumerate(words))


def _from_llm(text: str) -> Resume:
    data = llm.structure_resume(text)
    for entry in data["experience"] + data["projects"]:
        entry["facts"] = entry.pop("bullets")
    data["other_sections"] = [s for s in data.get("other_sections", []) if s.get("lines")]
    return Resume.from_dict(data)


def parse_resume(text: str) -> Resume:
    """Split draft text into a Resume. The draft's own bullets are stored as
    each entry's `facts`, so revisions can be checked against them.

    Uses the LLM when configured (handles unusual layouts) and falls back to
    the rule-based parser.
    """
    if llm.is_configured():
        try:
            return _from_llm(text)
        except (llm.LLMError, KeyError, TypeError):
            pass
    return parse_resume_heuristic(text)
