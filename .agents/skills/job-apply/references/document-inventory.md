# Local Document Inventory Guide (`job-apply`)

Use `tools/scan_local_docs.py` to locate and classify candidate attachments before filling a job portal form—without manually opening dozens of files or printing sensitive personal data.

## Command Usage

```bash
# Scan certificates folder and check facts.md portal readiness
python tools/scan_local_docs.py "Certificados" --facts facts.md

# Scan a specific tailored application folder
python tools/scan_local_docs.py "output/2026-12-02/AcmeCorp" --facts facts.md

# Scan workspace root (skips .git, .agents, tools, base, __pycache__)
python tools/scan_local_docs.py --facts facts.md
```

## Options

| Flag | Default | Purpose |
|---|---|---|
| `folder_path` (positional) | Workspace root | Directory to scan recursively |
| `--facts <path>` | `<repo_root>/facts.md` (if present) | Reports `filled_keys` and `pending_keys` from `## Portal Form Data` |
| `--max-pdf-pages <int>` | `2` | Maximum pages sampled per PDF for classification |
| `--show-values` | `false` | Optional flag to include raw portal field values (omitted by default for OPSEC) |

## Output Categories

Files (`.pdf`, `.docx`, `.png`, `.jpg`, `.jpeg`, `.txt`) are classified cleanly into neutral categories:
- `tailored_cv` — Tailored CVs inside `output/YYYY-MM-DD/<CompanyName>/`
- `cv_principal` — Root/general CV documents
- `certificacion` — Technical certifications, diplomas, badges, courses
- `formacion_academica` — Regular student certificates, degrees, transcripts
- `identificacion` — ID cards or personal identification scans
- `experiencia_laboral` — Job function certificates, recommendation letters
- `previsional` — Pension/health/tax administrative certificates
- `otro` — Unclassified supporting files

## Attachment Hygiene

- Prefer the tailored PDF under `output/YYYY-MM-DD/<CompanyName>/CV_<Role_Title>.pdf` as the primary CV upload.
- Never attach any certificate or document whose filename or text violates `## Never Claim` in `facts.md` (for example, attach `certiprof-certificado-auditor-interno-iso-27001-i27001ia.pdf` for `I27001IA™`).
