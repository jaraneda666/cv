# CV Markdown Schema (`tools/export_cv_template.py`)

Follow this exact Markdown contract so `tools/export_cv_template.py` maps every section deterministically into `assets/cv-template.docx` (`#0E2841` / `#215E99` banner, `Segoe UI`, 3-column skills table, native round bullets `numId="5"`, margins `26pt/26pt/32pt/32pt`, max 3 pages).

## 1. Required YAML Frontmatter

Place at the very top of the `.md` file:

```yaml
---
name: "JUAN CARLOS ARANEDA"
subtitle: "ESPECIALISTA EN CIBERSEGURIDAD | AUDITOR INTERNO ISO 27001 | SYSOPS & REDES"
contacts:
  - "+56 9 98179 5313"
  - "jaraneda@gmail.com"
  - "linkedin.com/in/jcaranedam"
  - "https://github.com/jaraneda666"
language: "es"
max_pages: 3
---
```

- `name` renders in Table 0 left cell, paragraph 0 (`18pt`, bold, `#FFFFFF`).
- `subtitle` renders in Table 0 left cell, paragraph 1 (`9.5pt`, bold, `#FFFFFF`). Keep to 1–2 concise lines.
- `contacts` renders in Table 0 right cell (`9.5pt`, `#FFFFFF`, up to 4 lines).
- `max_pages` defaults to `3` if omitted and can be overridden via `--max-pages`.

## 2. Section Headings (`## `)

```markdown
## PERFIL PROFESIONAL
```

- Renders `13.5pt`, bold, `#0E2841`, `keep_with_next=True`.
- `space_before=0` immediately after `<!-- pagebreak -->`; `2pt` on first section after banner; `2.5pt` elsewhere.

## 3. Three-Column Skills Table

Triggered automatically when a `## ` heading matches (case/accent-insensitive):
- `CONOCIMIENTO TÉCNICOS`
- `CONOCIMIENTOS TÉCNICOS`
- `HABILIDADES TÉCNICAS`
- `TECHNICAL SKILLS`

AND contains **exact 3** `### Column Heading` subsections with plain paragraph body text:

```markdown
## CONOCIMIENTO TÉCNICOS

### Administración de redes y sistemas:
Gestión de infraestructuras corporativas, Linux (RHEL, Ubuntu, Debian), Windows Server, VPN, VLAN, Cisco, Fortinet (FortiGate), Ubiquiti UniFi y OpenWrt.

### Ciberseguridad & Cumplimiento:
Auditoría interna SGSI (ISO/IEC 27001), ISO/IEC 42001, CIS Benchmark, PCI DSS, OWASP Top 10, DPO (Ley 21.719 / RGPD), Kali Linux, Burp Suite, Nessus y Qualys.

### Virtualización, Cloud & DevOps:
VMware ESXi, Proxmox VE, Hyper-V, Docker, AWS (EC2, S3, Route 53), GCP, NAS Synology (DRP, snapshots inmutables), PowerShell, Bash, Python y Ansible.
```

- Clones Table 1 from `cv-template.docx` (preserving top border and 3 equal columns).
- Column heading renders `8.8pt` bold `#0E2841`; column body renders `8.5pt` `#262626`.

## 4. Job Headers (`### Role Title | Dates`)

Any `### ` outside the 3-column skills table containing ` | ` renders as a two-line job header:

```markdown
### Especialista en Ciberseguridad - NIVEL4 CyberSecurity | OCTUBRE 2025 – JULIO 2026
```

- Left of ` | `: `11pt` bold `#0E2841`, `space_before=2.5pt`, `keep_with_next=True`.
- Right of ` | `: `9.5pt` `#0E2841`, `space_after=1pt`, `keep_with_next=True`.

## 5. Bullet Points (`- `)

```markdown
- **Auditorías de Cumplimiento & Hardening:** Ejecución de auditorías basadas en CIS Benchmark y PCI DSS...
- **Ingeniería en Ciberseguridad**: Instituto Profesional IACC | MARZO 2025 — Cursando.
- Plain bullet without bold prefix.
```

- Uses `List Paragraph` with native Word circular bullet XML (`numId="5"`).
- Justified, `9.1pt` `Segoe UI`, `#262626`, `space_before=0`, `space_after=0`, `line_spacing=1.0`.
- Both `- **Prefix:** text` and `- **Prefix**: text` render the prefix bold.

## 6. Body Paragraphs & Languages Line

- Standard paragraphs render justified, `9.5pt` `Segoe UI`, `#262626`, `space_after=2pt`.
- Single-line pipe-separated lines (e.g., Languages):
  ```markdown
  • Español: Nativo   |   • Inglés: Intermedio (lectura técnica, documentación de arquitectura y comunicación profesional, acreditado IACC).
  ```
  Automatically left-align when `|` is present so spacing never stretches awkwardly.

## 7. Explicit Page Breaks

Insert `<!-- pagebreak -->` on its own line to control pagination cleanly (typically after Job 1 on Page 1, so Page 2 opens with `## EXPERIENCIA LABORAL (CONTINUACIÓN)` or `## WORK EXPERIENCE (CONTINUED)`):

```markdown
<!-- pagebreak -->
```
