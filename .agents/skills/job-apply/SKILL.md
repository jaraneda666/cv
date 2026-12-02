---
name: job-apply
description: "Trigger: postular en portal, llenar ficha, job apply, SuccessFactors, Trabajando, Laborum, ChileTrabajos, LinkedIn Easy Apply, Cornerstone. Autofill portals via facts.md & PDFs; stop pre-submit."
license: Apache-2.0
metadata:
  author: "jaraneda666"
  version: "1.0"
---

## Activation Contract

Load when filling or preparing a job application on an ATS/portal (SAP SuccessFactors, Trabajando.cl, Laborum, ChileTrabajos, LinkedIn Easy Apply, Cornerstone/CSOD), indexing local attachments, or saving reusable portal fields to `facts.md`.

## Hard Rules

1. **Mandatory pre-submit human gate**: NEVER click final submit (`Enviar`, `Solicitar`, `Postular`, `Submit`). Stop on the final review step, summarize entered fields/files/answers, and let the user review and submit.
2. **Login & CAPTCHA handoff**: Never bypass login, MFA, CAPTCHA, or anti-bot gates. Pause, ask the user to complete it in the browser tab, and resume in the same session.
3. **Single source of truth (`facts.md`)**: Read `facts.md` (`## Portal Form Data` + verified facts) and the tailored CV under `output/YYYY-MM-DD/<CompanyName>/` first. Never fabricate personal, legal, educational, salary, or technical data. Enforce `## Never Claim` strictly (never mention Hacker Mentor; cite `CertiProf` for `I27001IA™`).
4. **Ask-once field persistence**: For any required reusable field missing or `<PENDIENTE>` in `facts.md` (RUT, comuna, address, postal code, salary, availability), ask once and persist via:
   `python tools/update_facts_form_data.py "Key=Value" [...]`
5. **Pipeline handoff with `cv-tailor`**: If no tailored CV PDF exists for the target company/role, offer (or run if requested) `cv-tailor` first to build `output/YYYY-MM-DD/<CompanyName>/CV_<Role_Title>.pdf`.
6. **Output confinement**: Return summaries and screening answers in chat only. If a portal requires uploading a separate cover-letter file, save it exclusively inside `output/YYYY-MM-DD/<CompanyName>/`.

## Decision Gates

| CV Attachment State | Action |
|---|---|
| Tailored PDF exists in `output/YYYY-MM-DD/<CompanyName>/` | Attach it and align all form answers to it |
| No tailored CV for target role | Offer or run `cv-tailor` first (`<= 3` pages PDF) |
| User provides another PDF path | Verify path exists and obeys `## Never Claim` |

| Portal Condition | Action |
|---|---|
| Authenticated form open | Fill from `facts.md` + tailored CV; stop pre-submit |
| Login wall, MFA, or CAPTCHA | Pause immediately; hand off to user, then resume |
| Cornerstone / CSOD AI-parsed CV | Prune duplicate/garbled cards and fill required `*` dropdowns before Step 4 |

## Execution Steps

1. Read `facts.md` and locate the tailored CV PDF in `output/YYYY-MM-DD/<CompanyName>/`.
2. If extra attachments are needed, run `python tools/scan_local_docs.py "<folder>" --facts facts.md`.
3. Follow ATS rules in `references/portales-chile.md`; pause immediately on login/MFA/CAPTCHA.
4. For missing/`<PENDIENTE>` reusable fields, ask once and run `python tools/update_facts_form_data.py "Key=Value" [...]`.
5. Upload the verified CV PDF, fill required fields, clean ATS parser artifacts, and draft truthful screening answers.
6. Stop BEFORE final submit and present the complete pre-submit review summary in chat.

## Output Contract

Return:
- Portal, company, role, and attached file path(s).
- Concise summary of filled fields, screening answers, and any persisted `facts.md` keys.
- Confirmation that execution stopped pre-submit for human review.

## References

- `references/portales-chile.md` — playbooks for SuccessFactors, Trabajando, Laborum, ChileTrabajos, LinkedIn Easy Apply, CSOD, and Chilean form rules.
- `references/document-inventory.md` — indexing local attachments via `tools/scan_local_docs.py`.
- `tools/update_facts_form_data.py` — safe CLI to persist reusable portal fields in `facts.md`.
