---
name: cv-tailor
description: "Trigger: tailor CV, adaptar CV, postular, job description, JD, cover letter, LinkedIn message, facts.md. Tailor CVs from base templates and export corporate DOCX/PDF (<=3 pages)."
license: Apache-2.0
metadata:
  author: "jaraneda666"
  version: "1.0"
---

## Activation Contract

Load when tailoring a CV for a job description (JD), preparing application outreach (cover letter, LinkedIn note/DM, email pitch, screening Q&A), or exporting a CV to the corporate DOCX/PDF template.

## Hard Rules

1. **One CV per prompt**: Never generate >1 CV per turn. If given multiple JDs, stop and ask which single role to build first.
2. **Truthfulness & `facts.md`**: Read `facts.md` and matching `base/*.md` first. Never invent tools, dates, certifications, or metrics. Enforce `## Never Claim` strictly (never mention Hacker Mentor; cite `CertiProf` for `I27001IA™`). Use direct, anti-AI technical prose.
3. **Output confinement**: Write ONLY `CV_<Role_Title>.md`, `.docx`, and `.pdf` inside `output/YYYY-MM-DD/<CompanyName>/`. Reuse existing company folder casing within that date folder. Never write tailored CVs to repo root.
4. **Mandatory DOCX & PDF export (`<= 3` pages)**: Follow `references/cv-markdown-schema.md` and ALWAYS run:
   `python tools/export_cv_template.py --input "<md_path>" --max-pages 3 --facts facts.md`
   On exit code `2` (>3 pages) or `3` (blocklist hit), revise `.md` and re-run until exit code is `0`.
5. **Outreach in chat only**: Return cover letters, LinkedIn messages, email pitches, and screening answers in chat only—never write them to disk unless explicitly asked.

## Decision Gates

| Mode | Output |
|---|---|
| `default` | Tailored CV (`.md`, `.docx`, `.pdf`) + brief JD match/gap summary |
| `cv only` | Tailored CV files + exporter result only |
| `+cover` / `+linkedin` / `+all` | Tailored CV + requested outreach/screening text in chat |

| JD Domain | Base Source | Language |
|---|---|---|
| Cybersecurity, GRC, ISO 27001, Pentest, CloudSec | `base/CV_Ciberseguridad_GRC_ES.md` | Match JD (ES/EN) |
| SysOps, SysAdmin, Infrastructure, Networks | `base/CV_Infraestructura_SysOps_ES.md` | Match JD (ES/EN) |
| Hybrid (Infra + Security) | Blend verified facts from both + `facts.md` | Match JD (ES/EN) |

## Execution Steps

1. Confirm a single target JD; stop and ask if multiple JDs were supplied.
2. Read `facts.md` and the matching `base/*.md`. Extract JD requirements, keywords, and language.
3. Map requirements strictly against verified facts; note honest gaps instead of fabricating skills.
4. Write `output/YYYY-MM-DD/<CompanyName>/CV_<Role_Title>.md` using `references/cv-markdown-schema.md`.
5. Execute `python tools/export_cv_template.py --input "<md_path>" --max-pages 3 --facts facts.md`.
6. If exit code is `2` or `3`, tighten/fix `.md` and re-run until exit code is `0`.
7. If outreach or screening Q&A is requested, draft in chat per `references/outreach-guides.md`, cross-checking every claim against the tailored CV and `facts.md`.

## Output Contract

Return:
- Saved `.md`, `.docx`, and `.pdf` paths under `output/YYYY-MM-DD/<CompanyName>/`.
- Exporter status (page count `/3`, exit code `0`, `0` blocklist hits).
- Concise JD alignment & gap note (unless `cv only`) plus any requested outreach in chat.

## References

- `references/cv-markdown-schema.md` — Markdown schema parsed by `tools/export_cv_template.py`.
- `references/outreach-guides.md` — ES/EN length caps and tone rules for outreach and screening Q&A.
- `assets/cv-template.docx` — corporate two-tone Word template (`#0E2841`/`#215E99`, 3-col skills table, `Segoe UI`, `numId=5`).
