# Project Agent Configuration (`cv`)

## Registered Project Skills

| Skill | Triggers | Path |
|---|---|---|
| `cv-tailor` | tailor CV, adaptar CV, postular, job description, JD, cover letter, LinkedIn message, facts.md | `.agents/skills/cv-tailor/SKILL.md` |

## Mandatory Workspace Contracts

- **Source of truth:** Read `facts.md` and the appropriate base CV under `base/` before tailoring any application. Never invent credentials, metrics, or tools, and strictly obey `## Never Claim`.
- **Output confinement:** Save all tailored CV files (`CV_<Role_Title>.md`, `.docx`, `.pdf`) exclusively inside `output/YYYY-MM-DD/<CompanyName>/`. Never place generated application files in the repository root.
- **Corporate template export (<= 3 pages):** Every tailored CV `.md` MUST be compiled and verified via:
  ```bash
  python tools/export_cv_template.py --input "<md_path>" --max-pages 3 --facts facts.md
  ```
- **Outreach policy:** Cover letters, LinkedIn messages, email pitches, and screening answers are returned in chat only unless explicitly requested on disk.
- **Protected files:** Do not modify existing root `CV - JUAN CARLOS ARANEDA*.pdf`/`.docx` files or `README.md` during job-tailoring workflows.
