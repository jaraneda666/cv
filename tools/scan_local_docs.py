#!/usr/bin/env python3
"""Scan and classify local candidate documents and summarize facts.md portal readiness.

Outputs clean UTF-8 JSON to stdout without exposing raw sensitive portal field
values unless `--show-values` is explicitly supplied.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import pypdf

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".txt"}
EXCLUDED_DIRS = {".git", ".agents", "tools", "__pycache__", "base", ".venv", "venv"}


def normalize_text(value: str) -> str:
    """Lowercase and remove diacritics for deterministic keyword matching."""
    decomposed = unicodedata.normalize("NFD", value)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", stripped).lower().strip()


def extract_pdf_snippet(pdf_path: Path, max_pages: int) -> tuple[str, int | None, str | None]:
    """Safely extract text from the first `max_pages` pages of a PDF."""
    try:
        reader = pypdf.PdfReader(str(pdf_path))
        if reader.is_encrypted:
            return "", len(reader.pages), "encrypted_pdf"
        total_pages = len(reader.pages)
        chunks: list[str] = []
        for page in reader.pages[: max(0, max_pages)]:
            txt = page.extract_text() or ""
            if txt.strip():
                chunks.append(txt)
        return "\n".join(chunks), total_pages, None
    except Exception as exc:
        return "", None, f"pdf_read_error: {type(exc).__name__}"


def classify_document(rel_path: Path, extracted_text: str) -> str:
    """Classify a document into neutral categories using path, filename, and text."""
    path_norm = normalize_text(rel_path.as_posix())
    name_norm = normalize_text(rel_path.name)
    text_norm = normalize_text(extracted_text[:4000])
    combined = f"{path_norm} {text_norm}"

    # 1. Tailored CV inside dated output folder
    if re.search(r"(^|/)output/\d{4}-\d{2}-\d{2}/", path_norm) and (
        "cv" in name_norm or "curriculum" in name_norm or "resume" in name_norm
    ):
        return "tailored_cv"

    # 2. Primary/general CV
    if re.search(r"(^|[\s_-])(cv|curriculum|resume)([\s_.-]|$)", name_norm) and (
        "certificado" not in name_norm
    ):
        return "cv_principal"

    # 3. Identification documents
    if any(
        kw in name_norm
        for kw in ("cedula", "carnet", "dni", "pasaporte", "passport", "licencia")
    ):
        return "identificacion"

    # 4. Previsional / administrative certificates
    if any(
        kw in combined
        for kw in (
            "afp",
            "fonasa",
            "isapre",
            "cotizaciones",
            "antecedentes",
            "previsional",
        )
    ) and "certificado" in combined:
        return "previsional"

    # 5. Academic formation (student status, degrees, transcripts)
    if any(
        kw in combined
        for kw in (
            "alumno regular",
            "certificado de titulo",
            "titulo profesional",
            "concentracion de notas",
            "licenciatura",
            "ingenieria en",
            "egreso",
        )
    ) and not any(kw in name_norm for kw in ("diploma", "coursera", "badge", "insignia")):
        return "formacion_academica"

    # 6. Work experience certificates
    if any(
        kw in combined
        for kw in (
            "descripcion de funciones",
            "certificado laboral",
            "certificado de antiguedad",
            "carta de recomendacion",
            "experiencia laboral",
        )
    ):
        return "experiencia_laboral"

    # 7. Certifications, diplomas, badges, courses
    if any(
        kw in path_norm
        for kw in (
            "certificados/",
            "certificado",
            "certificate",
            "diploma",
            "badge",
            "insignia",
            "curso",
            "workshop",
            "congreso",
            "coursera",
        )
    ) or any(
        kw in text_norm
        for kw in (
            "certificate of completion",
            "certifica que",
            "credencial",
            "diploma",
            "internal auditor",
            "sence",
        )
    ):
        return "certificacion"

    return "otro"


def parse_portal_form_data(facts_path: Path | None, show_values: bool) -> dict[str, Any] | None:
    """Summarize `## Portal Form Data` keys without leaking values by default."""
    if facts_path is None or not facts_path.is_file():
        return None

    raw = facts_path.read_text(encoding="utf-8")
    in_section = False
    filled_keys: list[str] = []
    pending_keys: list[str] = []
    values: dict[str, str] = {}

    for line in raw.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            heading_norm = normalize_text(stripped[3:])
            if heading_norm.startswith("portal form data"):
                in_section = True
                continue
            if in_section:
                break
        if not in_section:
            continue
        if not stripped or stripped.startswith("<!--"):
            continue

        m = re.match(r"^[-*]\s+\*\*(.+?):\*\*\s*(.*)$", stripped)
        if not m:
            m = re.match(r"^[-*]\s+\*\*(.+?)\*\*:\s*(.*)$", stripped)
        if not m:
            m = re.match(r"^[-*]\s+([^:]+):\s*(.*)$", stripped)
        if not m:
            continue

        key = m.group(1).strip()
        val = m.group(2).strip()
        is_pending = (not val) or ("<pendiente>" in val.lower()) or (val.lower() == "pendiente")
        if is_pending:
            pending_keys.append(key)
        else:
            filled_keys.append(key)
        if show_values:
            values[key] = val

    result: dict[str, Any] = {
        "facts_path": str(facts_path),
        "filled_count": len(filled_keys),
        "pending_count": len(pending_keys),
        "filled_keys": filled_keys,
        "pending_keys": pending_keys,
    }
    if show_values:
        result["values"] = values
    return result


def scan_folder(
    target_dir: Path, repo_root: Path, max_pdf_pages: int, use_default_exclusions: bool
) -> list[dict[str, Any]]:
    """Walk target_dir recursively and classify supported documents."""
    entries: list[dict[str, Any]] = []

    for root, dirs, files in os.walk(target_dir):
        if use_default_exclusions:
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        else:
            dirs[:] = sorted(d for d in dirs if d not in {".git", "__pycache__"})

        for filename in sorted(files):
            if filename.startswith("~$"):
                continue
            fpath = Path(root) / filename
            ext = fpath.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue

            try:
                rel_path = fpath.relative_to(repo_root)
            except ValueError:
                rel_path = fpath

            extracted_text = ""
            pdf_pages: int | None = None
            note: str | None = None

            if ext == ".pdf":
                extracted_text, pdf_pages, note = extract_pdf_snippet(fpath, max_pdf_pages)
            elif ext == ".txt":
                try:
                    extracted_text = fpath.read_text(encoding="utf-8", errors="ignore")[:2000]
                except Exception as exc:
                    note = f"txt_read_error: {type(exc).__name__}"

            category = classify_document(rel_path, extracted_text)
            item: dict[str, Any] = {
                "path": str(fpath),
                "relative_path": rel_path.as_posix(),
                "extension": ext,
                "size_bytes": fpath.stat().st_size,
                "category": category,
            }
            if pdf_pages is not None:
                item["pdf_pages"] = pdf_pages
            if note is not None:
                item["note"] = note
            entries.append(item)

    return entries


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    repo_root = Path(__file__).resolve().parent.parent
    default_facts = repo_root / "facts.md"

    parser = argparse.ArgumentParser(
        description="Index and classify local candidate documents and facts.md portal readiness."
    )
    parser.add_argument(
        "folder_path",
        nargs="?",
        default=None,
        help="Directory to scan (defaults to workspace root excluding tooling dirs).",
    )
    parser.add_argument(
        "--facts",
        default=None,
        help="Path to facts.md (defaults to <repo_root>/facts.md if present).",
    )
    parser.add_argument(
        "--max-pdf-pages",
        type=int,
        default=2,
        help="Maximum PDF pages sampled per file for classification (default: 2).",
    )
    parser.add_argument(
        "--show-values",
        action="store_true",
        help="Include raw Portal Form Data values in output (omitted by default for OPSEC).",
    )
    args = parser.parse_args(argv)

    use_default_exclusions = args.folder_path is None
    target_dir = Path(args.folder_path).resolve() if args.folder_path else repo_root
    if not target_dir.is_dir():
        print(f"ERROR: Target directory not found: {target_dir}", file=sys.stderr)
        return 1

    facts_path: Path | None = None
    if args.facts is not None:
        facts_path = Path(args.facts).resolve()
        if not facts_path.is_file():
            print(f"ERROR: Facts file not found: {facts_path}", file=sys.stderr)
            return 1
    elif default_facts.is_file():
        facts_path = default_facts

    documents = scan_folder(
        target_dir=target_dir,
        repo_root=repo_root,
        max_pdf_pages=args.max_pdf_pages,
        use_default_exclusions=use_default_exclusions,
    )

    counts_by_category: dict[str, int] = {}
    for doc in documents:
        cat = doc["category"]
        counts_by_category[cat] = counts_by_category.get(cat, 0) + 1

    payload: dict[str, Any] = {
        "scanned_directory": str(target_dir),
        "total_documents": len(documents),
        "counts_by_category": dict(sorted(counts_by_category.items())),
        "documents": documents,
    }

    portal_summary = parse_portal_form_data(facts_path, show_values=args.show_values)
    if portal_summary is not None:
        payload["portal_form_data"] = portal_summary

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
