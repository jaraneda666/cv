# Project Agent Configuration (`cv`)

## Registered Project Skills

| Skill | Triggers | Path |
|---|---|---|
| `cv-tailor` | tailor CV, adaptar CV, postular, job description, JD, cover letter, LinkedIn message, facts.md | `.agents/skills/cv-tailor/SKILL.md` |
| `job-apply` | postular en portal, llenar ficha, job apply, SuccessFactors, Trabajando, Laborum, ChileTrabajos, LinkedIn Easy Apply, Cornerstone | `.agents/skills/job-apply/SKILL.md` |

## Mandatory Workspace Contracts

- **2-step application pipeline:** Run `cv-tailor` first to build and verify `output/YYYY-MM-DD/<CompanyName>/CV_<Role_Title>.pdf`, then hand off to `job-apply` to autofill the target portal.
- **Source of truth:** Read `facts.md` (including `## Portal Form Data`) and the appropriate base CV under `base/` before tailoring or filling forms. Never invent credentials, metrics, legal/salary data, or tools, and strictly obey `## Never Claim`.
- **Ask-once portal persistence:** When a portal requires a reusable field marked `<PENDIENTE>` or missing in `facts.md`, ask the user once and persist it via:
  ```bash
  python tools/update_facts_form_data.py "Key=Value" [...]
  ```
- **Mandatory pre-submit human stop:** Never click final submit/apply buttons (`Enviar`, `Solicitar`, `Postular`, `Submit`) on any job portal; pause on the final review step and present a complete summary for human confirmation.
- **Output confinement:** Save all tailored CV files (`CV_<Role_Title>.md`, `.docx`, `.pdf`) and any portal-required cover-letter upload exclusively inside `output/YYYY-MM-DD/<CompanyName>/`. Never place generated application files in the repository root.
- **Corporate template export (<= 3 pages):** Every tailored CV `.md` MUST be compiled and verified via:
  ```bash
  python tools/export_cv_template.py --input "<md_path>" --max-pages 3 --facts facts.md
  ```
- **Outreach policy:** Cover letters, LinkedIn messages, email pitches, and screening answers are returned in chat only unless explicitly requested on disk.
- **Protected files:** Do not modify existing root `CV - JUAN CARLOS ARANEDA*.pdf`/`.docx` files or `README.md` during job-tailoring or portal-application workflows.
