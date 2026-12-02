#!/usr/bin/env python3
"""Safely update or append `Key=Value` entries under `## Portal Form Data` in facts.md.

Preserves all other sections of facts.md byte-for-byte, matches existing keys
case-insensitively, blocks values violating `## Never Claim`, and avoids printing
raw sensitive values to stdout.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

DEFAULT_SECTION_HEADER = "## Portal Form Data (Datos para Portales de Empleo)"


def normalize_key(text: str) -> str:
    """Case-insensitive, accent-insensitive normalized key for matching."""
    decomposed = unicodedata.normalize("NFD", text.strip())
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", stripped).lower()


def load_never_claim_terms(raw_text: str) -> list[str]:
    """Extract forbidden terms from `## Never Claim` section of facts.md."""
    cleaned = re.sub(r"<!--.*?-->", "", raw_text, flags=re.DOTALL)
    terms: list[str] = []
    in_section = False
    for line in cleaned.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            heading = stripped[3:].strip().lower()
            if heading == "never claim":
                in_section = True
                continue
            if in_section:
                break
        if not in_section or not re.match(r"^[-*]\s+", stripped):
            continue
        item = re.sub(r"^[-*]\s+", "", stripped)
        term = re.split(r"\s*[—–]\s*|\s+--\s+|\s*\(", item, maxsplit=1)[0]
        term = term.strip().strip("`*_\"' ")
        if term:
            terms.append(term)
    return terms


def check_never_claim(pairs: list[tuple[str, str]], forbidden_terms: list[str]) -> list[str]:
    """Check whether any key or value violates the `## Never Claim` blocklist."""
    hits: list[str] = []
    for key, val in pairs:
        combined = re.sub(r"\s+", " ", f"{key} {val}")
        for term in forbidden_terms:
            pattern = r"\s+".join(re.escape(tok) for tok in term.split())
            if pattern and re.search(pattern, combined, flags=re.IGNORECASE):
                hits.append(term)
    return sorted(set(hits))


def parse_kv_args(raw_pairs: list[str]) -> list[tuple[str, str]]:
    """Parse CLI `Key=Value` arguments strictly."""
    parsed: list[tuple[str, str]] = []
    for item in raw_pairs:
        if "=" not in item:
            raise ValueError(f"Invalid argument (expected 'Key=Value'): {item}")
        key, value = item.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            raise ValueError(f"Empty key in argument: {item}")
        parsed.append((key, value))
    return parsed


def extract_bullet_key(line: str) -> str | None:
    """Return key name if line is a `- **Key:** Value` or `- Key: Value` bullet."""
    stripped = line.strip()
    m = re.match(r"^[-*]\s+\*\*(.+?):\*\*\s*(.*)$", stripped)
    if m:
        return m.group(1).strip()
    m = re.match(r"^[-*]\s+\*\*(.+?)\*\*:\s*(.*)$", stripped)
    if m:
        return m.group(1).strip()
    m = re.match(r"^[-*]\s+([^:]+):\s*(.*)$", stripped)
    if m:
        return m.group(1).strip()
    return None


def update_portal_section(
    raw_text: str, updates: list[tuple[str, str]]
) -> tuple[str, list[str], list[str]]:
    """Update or append keys strictly within `## Portal Form Data`."""
    lines = raw_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    has_trailing_newline = raw_text.endswith("\n")
    if has_trailing_newline and lines and lines[-1] == "":
        lines = lines[:-1]

    section_start: int | None = None
    section_end: int = len(lines)

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("## "):
            heading_norm = normalize_key(stripped[3:])
            if section_start is None and heading_norm.startswith("portal form data"):
                section_start = idx
            elif section_start is not None:
                section_end = idx
                break

    updated_keys: list[str] = []
    added_keys: list[str] = []

    if section_start is None:
        if lines and lines[-1].strip() != "":
            lines.append("")
        lines.append(DEFAULT_SECTION_HEADER)
        for key, value in updates:
            lines.append(f"- **{key}:** {value}")
            added_keys.append(key)
    else:
        before = lines[: section_start + 1]
        section_lines = lines[section_start + 1 : section_end]
        after = lines[section_end:]

        # Preserve any trailing blank lines before the next section
        trailing_blanks: list[str] = []
        while section_lines and section_lines[-1].strip() == "":
            trailing_blanks.insert(0, section_lines.pop())

        for key, value in updates:
            norm_target = normalize_key(key)
            matched_idx: int | None = None
            existing_key_label = key
            for i, sline in enumerate(section_lines):
                found_key = extract_bullet_key(sline)
                if found_key is not None and normalize_key(found_key) == norm_target:
                    matched_idx = i
                    existing_key_label = found_key
                    break

            if matched_idx is not None:
                section_lines[matched_idx] = f"- **{existing_key_label}:** {value}"
                updated_keys.append(existing_key_label)
            else:
                section_lines.append(f"- **{key}:** {value}")
                added_keys.append(key)

        lines = before + section_lines + trailing_blanks + after

    out_text = "\n".join(lines) + "\n"
    return out_text, updated_keys, added_keys


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    repo_root = Path(__file__).resolve().parent.parent
    default_facts = repo_root / "facts.md"

    parser = argparse.ArgumentParser(
        description="Persist reusable portal form fields under `## Portal Form Data` in facts.md."
    )
    parser.add_argument(
        "--facts",
        default=str(default_facts),
        help="Path to facts.md (defaults to <repo_root>/facts.md).",
    )
    parser.add_argument(
        "pairs",
        nargs="+",
        help='One or more "Key=Value" entries to update or add.',
    )
    args = parser.parse_args(argv)

    facts_path = Path(args.facts).resolve()
    if not facts_path.is_file():
        print(f"ERROR: Facts file not found: {facts_path}", file=sys.stderr)
        return 1

    try:
        updates = parse_kv_args(args.pairs)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    raw_text = facts_path.read_text(encoding="utf-8")
    forbidden_terms = load_never_claim_terms(raw_text)
    hits = check_never_claim(updates, forbidden_terms)
    if hits:
        print(
            f"FAIL: Refusing to persist Never Claim term(s): {', '.join(hits)}",
            file=sys.stderr,
        )
        return 3

    new_text, updated_keys, added_keys = update_portal_section(raw_text, updates)
    facts_path.write_text(new_text, encoding="utf-8", newline="\n")

    print(
        f"OK: Updated {facts_path.name} "
        f"(updated={updated_keys or '[]'}, added={added_keys or '[]'})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
