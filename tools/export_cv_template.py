#!/usr/bin/env python3
"""Deterministic corporate CV exporter (Markdown -> DOCX + PDF).

Renders a structured CV Markdown file into the corporate two-tone Word template
(#0E2841 / #215E99 banner, 3-column Technical Skills table, Segoe UI typography,
native circular bullets numId=5), exports PDF via isolated Microsoft Word COM
(DispatchEx), and verifies page budget and facts.md Never Claim guardrails.
"""

from __future__ import annotations

import argparse
import copy
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.shared import Pt, RGBColor
import pypdf

NAVY = RGBColor(0x0E, 0x28, 0x41)       # #0E2841
DARK_GRAY = RGBColor(0x26, 0x26, 0x26)  # #262626
WHITE = RGBColor(0xFF, 0xFF, 0xFF)      # #FFFFFF
FONT_NAME = "Segoe UI"

SKILLS_SECTION_NAMES = {
    "CONOCIMIENTO TECNICOS",
    "CONOCIMIENTOS TECNICOS",
    "HABILIDADES TECNICAS",
    "TECHNICAL SKILLS",
}

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NUM_XML = (
    f'<w:numPr xmlns:w="{W_NS}">'
    '<w:ilvl w:val="0"/>'
    '<w:numId w:val="5"/>'
    "</w:numPr>"
)
DEFAULT_SECTPR_XML = (
    f'<w:sectPr xmlns:w="{W_NS}">'
    '<w:pgSz w:w="12240" w:h="15840"/>'
    '<w:pgMar w:top="520" w:right="640" w:bottom="520" w:left="640" '
    'w:header="720" w:footer="720" w:gutter="0"/>'
    '<w:cols w:space="720"/>'
    '<w:docGrid w:linePitch="360"/>'
    "</w:sectPr>"
)


def normalize_heading(text: str) -> str:
    """Uppercase and strip diacritics for accent-insensitive section matching."""
    decomposed = unicodedata.normalize("NFD", text.strip())
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", stripped).upper()


def strip_quotes(value: str) -> str:
    """Remove matching outer single or double quotes from a YAML scalar."""
    val = value.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def parse_frontmatter(raw_text: str) -> tuple[dict[str, Any], str]:
    """Parse minimal YAML frontmatter using stdlib Python only."""
    text = raw_text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break

    if end_idx is None:
        return {}, text

    meta: dict[str, Any] = {}
    current_list_key: str | None = None

    for line in lines[1:end_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if current_list_key is not None and re.match(r"^\s*-\s+", line):
            item = re.sub(r"^\s*-\s+", "", line).strip()
            meta[current_list_key].append(strip_quotes(item))
            continue

        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", stripped)
        if not match:
            current_list_key = None
            continue

        key, val = match.group(1).strip(), match.group(2).strip()
        if val == "":
            meta[key] = []
            current_list_key = key
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            meta[key] = [strip_quotes(x) for x in inner.split(",") if x.strip()]
            current_list_key = None
        else:
            meta[key] = strip_quotes(val)
            current_list_key = None

    body = "\n".join(lines[end_idx + 1 :])
    return meta, body


def parse_markdown_blocks(body: str) -> list[dict[str, Any]]:
    """Parse CV markdown body into ordered semantic blocks."""
    lines = body.splitlines()
    blocks: list[dict[str, Any]] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if re.fullmatch(r"<!--\s*pagebreak\s*-->", stripped, flags=re.IGNORECASE):
            blocks.append({"type": "pagebreak"})
            i += 1
            continue

        # Ignore other single-line HTML comments
        if stripped.startswith("<!--") and stripped.endswith("-->"):
            i += 1
            continue

        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            i += 1

            # Check for 3-column skills table under recognized section names
            if normalize_heading(heading) in SKILLS_SECTION_NAMES:
                look = i
                columns: list[tuple[str, str]] = []
                valid_table = True
                while look < n:
                    l_str = lines[look].strip()
                    if not l_str:
                        look += 1
                        continue
                    if l_str.startswith("## ") or re.fullmatch(
                        r"<!--\s*pagebreak\s*-->", l_str, flags=re.IGNORECASE
                    ):
                        break
                    if l_str.startswith("### "):
                        col_title = l_str[4:].strip()
                        look += 1
                        col_body_lines: list[str] = []
                        while look < n:
                            b_str = lines[look].strip()
                            if not b_str:
                                look += 1
                                continue
                            if (
                                b_str.startswith("### ")
                                or b_str.startswith("## ")
                                or re.fullmatch(
                                    r"<!--\s*pagebreak\s*-->",
                                    b_str,
                                    flags=re.IGNORECASE,
                                )
                            ):
                                break
                            col_body_lines.append(b_str)
                            look += 1
                        columns.append((col_title, " ".join(col_body_lines).strip()))
                    else:
                        valid_table = False
                        break

                if valid_table and len(columns) == 3:
                    blocks.append(
                        {
                            "type": "skills_table",
                            "heading": heading,
                            "columns": columns,
                        }
                    )
                    i = look
                    continue

            blocks.append({"type": "section", "text": heading})
            continue

        if stripped.startswith("### "):
            raw_h3 = stripped[4:].strip()
            if " | " in raw_h3:
                title, dates = raw_h3.rsplit(" | ", 1)
                blocks.append(
                    {
                        "type": "job_header",
                        "title": title.strip(),
                        "dates": dates.strip(),
                    }
                )
            else:
                blocks.append({"type": "subheading", "text": raw_h3})
            i += 1
            continue

        if re.match(r"^[-*]\s+", stripped):
            item_text = re.sub(r"^[-*]\s+", "", stripped)
            blocks.append({"type": "bullet", "text": item_text})
            i += 1
            continue

        # Regular paragraph: accumulate consecutive plain lines
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("## ")
                or nxt.startswith("### ")
                or re.match(r"^[-*]\s+", nxt)
                or nxt.startswith("<!--")
            ):
                break
            para_lines.append(nxt)
            i += 1
        blocks.append({"type": "paragraph", "text": " ".join(para_lines)})

    return blocks


def add_formatted_runs(
    paragraph: docx.text.paragraph.Paragraph,
    text: str,
    size_pt: float,
    color: RGBColor,
    base_bold: bool = False,
) -> None:
    """Add runs supporting inline **bold** segments while preserving font style."""
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if not part:
            continue
        is_bold = base_bold
        content = part
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            is_bold = True
            content = part[2:-2]
        run = paragraph.add_run(content)
        run.font.name = FONT_NAME
        run.font.size = Pt(size_pt)
        run.font.bold = is_bold
        run.font.color.rgb = color


def insert_table_before_sectpr(doc: docx.Document, tbl_elem: Any) -> None:
    """Insert a cloned w:tbl element before trailing w:sectPr so OOXML stays valid."""
    body = doc._body._body
    sect_pr = body.find(f"{{{W_NS}}}sectPr")
    if sect_pr is not None:
        sect_pr.addprevious(tbl_elem)
    else:
        body.append(tbl_elem)


def populate_banner(doc: docx.Document, meta: dict[str, Any]) -> None:
    """Populate Table 0 banner cells with name, subtitle, and contact lines."""
    t0 = doc.tables[0]
    c0 = t0.cell(0, 0)
    while len(c0.paragraphs) < 2:
        c0.add_paragraph()

    p_name = c0.paragraphs[0]
    p_name.text = ""
    r_name = p_name.add_run(str(meta.get("name", "")))
    r_name.font.name = FONT_NAME
    r_name.font.size = Pt(18.0)
    r_name.font.bold = True
    r_name.font.color.rgb = WHITE

    p_sub = c0.paragraphs[1]
    p_sub.text = ""
    r_sub = p_sub.add_run(str(meta.get("subtitle", "")))
    r_sub.font.name = FONT_NAME
    r_sub.font.size = Pt(9.5)
    r_sub.font.bold = True
    r_sub.font.color.rgb = WHITE

    for extra_p in c0.paragraphs[2:]:
        extra_p._element.getparent().remove(extra_p._element)

    contacts = meta.get("contacts", [])
    if isinstance(contacts, str):
        contacts = [contacts]

    c1 = t0.cell(0, 1)
    for idx, txt in enumerate(contacts):
        p = c1.paragraphs[idx] if idx < len(c1.paragraphs) else c1.add_paragraph()
        p.text = ""
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(str(txt))
        r.font.name = FONT_NAME
        r.font.size = Pt(9.5)
        r.font.color.rgb = WHITE

    for extra_p in c1.paragraphs[len(contacts) :]:
        extra_p._element.getparent().remove(extra_p._element)


def build_docx(
    md_path: Path, template_path: Path, output_docx: Path
) -> dict[str, Any]:
    """Render Markdown CV into the corporate Word template and save DOCX."""
    raw_md = md_path.read_text(encoding="utf-8")
    meta, body_md = parse_frontmatter(raw_md)
    blocks = parse_markdown_blocks(body_md)

    doc = docx.Document(str(template_path))
    if len(doc.tables) < 2:
        raise RuntimeError(
            f"Template {template_path} must contain Table 0 (banner) and Table 1 (3-col skills)."
        )

    # Preserve deep copy of Table 1 before clearing body
    t1_template = copy.deepcopy(doc.tables[1]._tbl)

    # Populate Table 0 (banner)
    populate_banner(doc, meta)

    # Clear all body children except Table 0 and trailing sectPr
    body = doc._body._body
    sect_pr = body.find(f"{{{W_NS}}}sectPr")
    for child in list(body)[1:]:
        if child is not sect_pr:
            body.remove(child)

    if sect_pr is None:
        sect_pr = parse_xml(DEFAULT_SECTPR_XML)
        body.append(sect_pr)

    # Enforce exact corporate margins
    sec = doc.sections[0]
    sec.top_margin = Pt(26)
    sec.bottom_margin = Pt(26)
    sec.left_margin = Pt(32)
    sec.right_margin = Pt(32)

    def add_section_heading(title: str, space_before: float) -> None:
        p = doc.add_paragraph()
        p.style = "Normal"
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        r = p.add_run(title)
        r.font.name = FONT_NAME
        r.font.size = Pt(13.5)
        r.font.bold = True
        r.font.color.rgb = NAVY

    def add_job_header(title: str, dates: str) -> None:
        p1 = doc.add_paragraph()
        p1.style = "Normal"
        p1.paragraph_format.space_before = Pt(2.5)
        p1.paragraph_format.space_after = Pt(0)
        p1.paragraph_format.line_spacing = 1.0
        p1.paragraph_format.keep_with_next = True
        r1 = p1.add_run(title)
        r1.font.name = FONT_NAME
        r1.font.size = Pt(11.0)
        r1.font.bold = True
        r1.font.color.rgb = NAVY

        p2 = doc.add_paragraph()
        p2.style = "Normal"
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(1)
        p2.paragraph_format.line_spacing = 1.0
        p2.paragraph_format.keep_with_next = True
        r2 = p2.add_run(dates)
        r2.font.name = FONT_NAME
        r2.font.size = Pt(9.5)
        r2.font.color.rgb = NAVY

    def add_bullet(raw_text: str) -> None:
        p = doc.add_paragraph(style="List Paragraph")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p._p.get_or_add_pPr().append(parse_xml(NUM_XML))

        m1 = re.match(r"^\*\*(.+?):\*\*\s*(.*)$", raw_text)
        m2 = re.match(r"^\*\*(.+?)\*\*:\s*(.*)$", raw_text)
        if m1:
            prefix, rest = f"{m1.group(1)}: ", m1.group(2)
        elif m2:
            prefix, rest = f"{m2.group(1)}: ", m2.group(2)
        else:
            prefix, rest = "", raw_text

        if prefix:
            r_b = p.add_run(prefix)
            r_b.font.name = FONT_NAME
            r_b.font.size = Pt(9.1)
            r_b.font.bold = True
            r_b.font.color.rgb = DARK_GRAY

        if rest:
            add_formatted_runs(p, rest, size_pt=9.1, color=DARK_GRAY, base_bold=False)

    def add_body_paragraph(text: str) -> None:
        p = doc.add_paragraph()
        p.style = "Normal"
        if "|" in text:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        add_formatted_runs(p, text, size_pt=9.5, color=DARK_GRAY, base_bold=False)

    def add_skills_table(heading: str, columns: list[tuple[str, str]], space_before: float) -> None:
        add_section_heading(heading, space_before=space_before)
        t1_clone = copy.deepcopy(t1_template)
        insert_table_before_sectpr(doc, t1_clone)
        t1_new = doc.tables[-1]

        for col_idx, (col_heading, col_body) in enumerate(columns):
            cell = t1_new.cell(0, col_idx)
            p = cell.paragraphs[0]
            p.text = ""
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0

            heading_clean = col_heading.strip()
            r_h = p.add_run(f"{heading_clean}\n")
            r_h.font.name = FONT_NAME
            r_h.font.bold = True
            r_h.font.size = Pt(8.8)
            r_h.font.color.rgb = NAVY

            add_formatted_runs(p, col_body, size_pt=8.5, color=DARK_GRAY, base_bold=False)

            for extra_p in cell.paragraphs[1:]:
                extra_p._element.getparent().remove(extra_p._element)

    after_pagebreak = False
    first_section = True

    for block in blocks:
        btype = block["type"]
        if btype == "pagebreak":
            doc.add_page_break()
            after_pagebreak = True
        elif btype == "section":
            sb = 0.0 if after_pagebreak else (2.0 if first_section else 2.5)
            add_section_heading(block["text"], space_before=sb)
            after_pagebreak = False
            first_section = False
        elif btype == "skills_table":
            sb = 0.0 if after_pagebreak else (2.0 if first_section else 2.5)
            add_skills_table(block["heading"], block["columns"], space_before=sb)
            after_pagebreak = False
            first_section = False
        elif btype == "job_header":
            add_job_header(block["title"], block["dates"])
            after_pagebreak = False
        elif btype == "subheading":
            p = doc.add_paragraph()
            p.style = "Normal"
            p.paragraph_format.space_before = Pt(2.5)
            p.paragraph_format.space_after = Pt(0.5)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = True
            r = p.add_run(block["text"])
            r.font.name = FONT_NAME
            r.font.size = Pt(11.0)
            r.font.bold = True
            r.font.color.rgb = NAVY
            after_pagebreak = False
        elif btype == "bullet":
            add_bullet(block["text"])
            after_pagebreak = False
        elif btype == "paragraph":
            add_body_paragraph(block["text"])
            after_pagebreak = False

    output_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx))
    return meta


def export_pdf_via_word(docx_path: Path, pdf_path: Path) -> None:
    """Export DOCX to PDF via an isolated Microsoft Word COM instance."""
    import pythoncom
    import win32com.client

    abs_docx = os.path.abspath(str(docx_path))
    abs_pdf = os.path.abspath(str(pdf_path))
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    pythoncom.CoInitialize()
    word = None
    w_doc = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        w_doc = word.Documents.Open(abs_docx, ReadOnly=True)
        w_doc.SaveAs(abs_pdf, FileFormat=17)
    finally:
        if w_doc is not None:
            try:
                w_doc.Close(SaveChanges=0)
            except Exception:
                pass
        if word is not None:
            try:
                word.Quit(SaveChanges=0)
            except Exception:
                pass
        pythoncom.CoUninitialize()


def load_never_claim_terms(facts_path: Path | None) -> list[str]:
    """Extract forbidden terms from the `## Never Claim` section of facts.md."""
    if facts_path is None or not facts_path.is_file():
        return []

    raw = facts_path.read_text(encoding="utf-8")
    # Remove HTML comments so template placeholder comments are ignored
    cleaned = re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)

    terms: list[str] = []
    in_never_claim = False

    for line in cleaned.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            heading = stripped[3:].strip().lower()
            if heading == "never claim":
                in_never_claim = True
                continue
            if in_never_claim:
                break
        if not in_never_claim:
            continue
        if not stripped or not re.match(r"^[-*]\s+", stripped):
            continue

        item = re.sub(r"^[-*]\s+", "", stripped)
        # Take text before em-dash, en-dash, double hyphen, or opening parenthesis
        term = re.split(r"\s*[—–]\s*|\s+--\s+|\s*\(", item, maxsplit=1)[0]
        term = term.strip().strip("`*_\"' ")
        if term:
            terms.append(term)

    return terms


def find_blocklist_hits(text: str, forbidden_terms: list[str]) -> list[str]:
    """Scan text case-insensitively (whitespace-normalized) for forbidden terms."""
    normalized_text = re.sub(r"\s+", " ", text)
    hits: list[str] = []
    for term in forbidden_terms:
        pattern = r"\s+".join(re.escape(tok) for tok in term.split())
        if pattern and re.search(pattern, normalized_text, flags=re.IGNORECASE):
            hits.append(term)
    return hits


def extract_docx_text(docx_path: Path) -> str:
    """Extract plain text from paragraphs and tables of a DOCX file."""
    doc = docx.Document(str(docx_path))
    chunks: list[str] = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                chunks.append(cell.text)
    return "\n".join(chunks)


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parent.parent
    default_template = (
        repo_root / ".agents" / "skills" / "cv-tailor" / "assets" / "cv-template.docx"
    )
    default_facts = repo_root / "facts.md"

    parser = argparse.ArgumentParser(
        description="Export a structured Markdown CV into corporate DOCX and PDF."
    )
    parser.add_argument(
        "--input", required=True, help="Path to the input Markdown CV file."
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Output directory (defaults to input file's parent directory).",
    )
    parser.add_argument(
        "--template",
        default=str(default_template),
        help="Path to corporate DOCX template asset.",
    )
    parser.add_argument(
        "--facts",
        default=None,
        help="Path to facts.md containing `## Never Claim` blocklist.",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Maximum allowed PDF page count (defaults to frontmatter max_pages or 3).",
    )
    parser.add_argument(
        "--no-pdf",
        action="store_true",
        help="Export DOCX only (skip Word COM PDF generation).",
    )
    args = parser.parse_args(argv)

    md_path = Path(args.input).resolve()
    if not md_path.is_file():
        print(f"ERROR: Input Markdown file not found: {md_path}", file=sys.stderr)
        return 1

    template_path = Path(args.template).resolve()
    if not template_path.is_file():
        print(f"ERROR: Template DOCX file not found: {template_path}", file=sys.stderr)
        return 1

    output_dir = (
        Path(args.output_dir).resolve() if args.output_dir else md_path.parent
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    facts_path: Path | None = None
    if args.facts is not None:
        facts_path = Path(args.facts).resolve()
        if not facts_path.is_file():
            print(f"ERROR: Facts file not found: {facts_path}", file=sys.stderr)
            return 1
    elif default_facts.is_file():
        facts_path = default_facts

    output_docx = output_dir / f"{md_path.stem}.docx"
    output_pdf = output_dir / f"{md_path.stem}.pdf"

    meta = build_docx(md_path, template_path, output_docx)

    if args.max_pages is not None:
        max_pages = args.max_pages
    elif "max_pages" in meta:
        try:
            max_pages = int(str(meta["max_pages"]).strip())
        except ValueError:
            max_pages = 3
    else:
        max_pages = 3

    forbidden_terms = load_never_claim_terms(facts_path)

    if args.no_pdf:
        docx_text = extract_docx_text(output_docx)
        hits = find_blocklist_hits(docx_text, forbidden_terms)
        if hits:
            print(
                f"FAIL: Forbidden term(s) found from Never Claim blocklist: {', '.join(hits)}"
            )
            return 3
        print(f"PASS: Exported DOCX only ({output_docx}, 0 blocklist hits)")
        return 0

    export_pdf_via_word(output_docx, output_pdf)

    reader = pypdf.PdfReader(str(output_pdf))
    total_pages = len(reader.pages)
    page_texts: list[str] = []

    print(f"PDF: {output_pdf}")
    print(f"Total pages: {total_pages} (max allowed: {max_pages})")
    for idx, page in enumerate(reader.pages, start=1):
        txt = page.extract_text() or ""
        page_texts.append(txt)
        print(f"  Page {idx}: {len(txt)} chars")

    if total_pages > max_pages:
        print(f"FAIL: Page count ({total_pages}) exceeds max_pages ({max_pages})")
        return 2

    full_pdf_text = "\n".join(page_texts)
    hits = find_blocklist_hits(full_pdf_text, forbidden_terms)
    if hits:
        print(
            f"FAIL: Forbidden term(s) found from Never Claim blocklist: {', '.join(hits)}"
        )
        return 3

    print(
        f"PASS: Exported DOCX and PDF ({total_pages}/{max_pages} pages, 0 blocklist hits)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
