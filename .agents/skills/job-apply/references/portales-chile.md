# Chilean & International Job Portals Playbook (`job-apply`)

All personal, legal, educational, salary, and career values MUST come exclusively from `facts.md` (`## Portal Form Data` and verified sections) and the tailored CV under `output/YYYY-MM-DD/<CompanyName>/`. Never hardcode personal data or click final submit without explicit user action.

## Portal-Specific Rules

### 1. SAP SuccessFactors (`career*.sapsf.com`)
- Often splits the application into profile creation + dynamic repeating blocks (Education, Experience, Languages, Attachments).
- Verify dynamic tables carefully: confirm each added row is saved in the DOM before advancing.
- Salary expectation fields are typically numeric-only (strip currency symbols, dots, and text; use verified net CLP figure from `facts.md` or confirm with user).
- **Pre-submit stop:** Pause before clicking `Solicitar`, `Actualizar`, `Enviar`, or `Submit`.

### 2. Trabajando.cl / Red Trabajando (`*.trabajando.cl`)
- Requires active session (RUT or email + password). If logged out or MFA/CAPTCHA appears, pause and ask the user to log in.
- Profile fields are usually preloaded; verify uploaded CV matches the tailored PDF when the portal allows per-application attachments.
- Most listings ask 2–5 open screening questions (technical stack, availability, salary expectation, modality). Draft concise, factual answers grounded strictly in the tailored CV and `facts.md`.
- **Pre-submit stop:** Pause before clicking `Postular` / `Enviar postulación`.

### 3. Laborum / Bumeran (`laborum.cl`)
- Offers 1-click apply or a recruiter modal with screening questions and net salary expectation (`Renta líquida esperada` in CLP).
- Select the education dropdown value strictly matching `facts.md` (never upgrade an in-progress degree to completed/titulado).
- **Pre-submit stop:** Pause before final `Postularme` / `Enviar` button.

### 4. ChileTrabajos (`chiletrabajos.cl`)
- Supports direct application form or recruiter message box alongside CV upload.
- Keep the cover message concise (<= 120–150 words), factual, and aligned with the tailored CV and `facts.md`.
- **Pre-submit stop:** Pause before clicking `Postular` / `Enviar`.

### 5. LinkedIn Easy Apply (`linkedin.com/jobs`)
- Requires an active authenticated LinkedIn session in the browser. Never attempt automated login or bypass security checks.
- Multi-step modal: contact info, tailored CV PDF upload, screening questions (years of experience, languages, work authorization, salary).
- Cross-check numeric years-of-experience fields strictly against dates in `facts.md`.
- **Pre-submit stop:** Advance only up to `Revisar su solicitud` / `Review`, then stop before clicking `Enviar solicitud` / `Submit application`.

### 6. Cornerstone OnDemand / CSOD (`*.csod.com`)
- Typically uses a 4-step wizard; full job requisition detail is often accessible at `/home/requisition/<ID>`.
- `Estado` / Region field often enforces a strict **<= 30 character** limit (use concise value from `facts.md`, e.g., `Metropolitana`).
- After CV upload, CSOD's AI parser frequently creates duplicate or malformed Education, Experience, and Skills cards:
  1. Audit every auto-parsed block against the tailored CV and `facts.md`.
  2. Delete garbled/duplicate entries and fix broken dates or institution names.
  3. Fill every required (`*`) dropdown (degree status, country, modality, notice period) before advancing to Step 4.
- **Pre-submit stop:** Stop on Step 4 review before final `Enviar` / `Submit`.

## General Chilean Portal Conventions

- **RUT format variants:** Read the verified RUT from `facts.md` (or ask once and persist via `tools/update_facts_form_data.py`). Adapt formatting strictly to what the input mask expects:
  - Dotted with hyphen (`XX.XXX.XXX-K`)
  - Hyphen only (`XXXXXXXX-K`)
  - Digits + check digit without punctuation (`XXXXXXXXK`)
- **Education level:** Align strictly with `facts.md` (`Nivel Educacional (Portales)` and `## Academic Background`). Never claim a degree is completed if `facts.md` states `Cursando` or `Formación cursada`.
- **Salary expectation (`Renta líquida CLP`):** Read from `facts.md` (`Pretensión Renta Líquida CLP`). If `<PENDIENTE>`, ask the user once (optionally persist for reuse or treat as role-specific if user prefers).
- **Mandatory human confirmation:** On every portal, stop at the final review step and present a full summary before any submission occurs.
