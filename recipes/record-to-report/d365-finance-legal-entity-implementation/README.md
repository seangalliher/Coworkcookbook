# D365 Finance Legal Entity Implementation

Guarded, evidence-driven Cowork skill that orchestrates an end-to-end Dynamics 365 Finance legal-entity implementation — configuring GL, AP, AR, bank, and tax from a reference company with independent validation, a live control workbook, HTML dashboard, and readiness report.

> ⚠ **This skill modifies Dynamics 365 data.** It creates a legal entity and writes company-scoped ledger, number sequence, General Ledger, Accounts Payable, Accounts Receivable, Cash & Bank, and Sales Tax configuration in Dynamics 365 Finance. Run it only in an authorized sandbox environment and never against production without explicit authorization.

## Business value

Turns a multi-week Dynamics 365 Finance company setup into a governed, repeatable workflow with strict separation between configuration and independent validation. Protects shared and reference-company setup, gates posting and external actions behind explicit approvals, and produces an audit-ready control workbook, live HTML dashboard, and readiness report.

## What it does

`d365-finance-legal-entity-implementation` is a multi-agent orchestration skill for Dynamics 365 Finance that executes an approved legal-entity rollout from discovery through final readiness reporting:

1. **Discovery & Consolidated Intake (`W00`, `W02`)** — Inspects the connected environment, user roles, entity metadata, existing companies, and reference-company configuration (`USMF`), then asks a single consolidated question set for any unresolved business decisions.
2. **Monitoring Before Writes (`W01`)** — Establishes a persistent 11-sheet Excel control workbook and a self-contained HTML dashboard (including an append-only blackboard, evidence register `E0`–`E10`, work-item register `W00`–`W99`, and acceptance matrix `A00`–`A99`) and verifies end-to-end telemetry before touching Finance.
3. **Guarded Dependency-Ordered Configuration (`W10`–`W70`)** — Assigns bounded specialists with exclusive object leases, idempotency keys, and query-before-retry safeguards across:
   - **Legal Entity (`W10`)**: Identity and address-only payload with near-match isolation and no unintended ledger creation.
   - **Ledger Foundation (`W20`, `W21`)**: Associates existing approved chart of accounts, fiscal calendar, currencies, exchange-rate types, and active account structures in reference-company order without mutating shared setup.
   - **General Ledger (`W30`)**: Creates target-scoped number sequences (`ScopeType=DataArea`), updates pre-seeded blank references in place, and configures journal names and automatic posting accounts.
   - **AP, AR, Bank & Tax (`W40`, `W50`, `W60`, `W70`)**: Configures target-only groups, posting profiles, terms, methods, unmistakably fictitious bank records (leaving routing/IBAN/transmission fields blank), and non-statutory demo tax setup.
4. **Independent Validation & Posting Gate (`W80`–`W95`)** — An independent validator re-reads actual Dynamics 365 Finance state after every write before marking any work item `Validated`. The posting gate stays closed until configuration checks pass, explicit test-posting approval is recorded, and posting/form/role interfaces are confirmed available.
5. **Freeze, Health Check & Readiness Package (`W99`)** — Freezes configuration, runs a fresh readback across Finance and all monitoring artifacts, and issues an honest verdict (`READY FOR THE APPROVED SCOPE`, `NOT READY`, or `VALIDATION INCOMPLETE`) alongside a Word readiness report and validated PDF copy.

## Prerequisites

- Copilot Cowork access with Microsoft 365 file (Excel, Word, PDF), Teams, and artifact capabilities
- Install the `d365-finance-legal-entity-implementation` skill — either upload the packaged `skill.zip` or place the `skill/` folder at `Documents/Cowork/skills/d365-finance-legal-entity-implementation/` in your OneDrive
- Cowork Dynamics 365 ERP plugin enabled and connected to an authorized sandbox Dynamics 365 Finance environment
- Appropriate Dynamics 365 Finance security roles to read reference-company setup and create/configure legal-entity, ledger, GL, AP, AR, bank, and tax entities
- A restricted Microsoft Teams channel or approved SharePoint workspace for the live control workbook, blackboard, evidence register, and readiness deliverables

## Step-by-step

1. Click **Download skill package** on the recipe page (or extract `skill.zip` from this folder) and install `d365-finance-legal-entity-implementation` into `Documents/Cowork/skills/d365-finance-legal-entity-implementation/` in OneDrive, including the `references/` subfolder.
2. Start a new Cowork task and confirm the **Dynamics 365 ERP** plugin is enabled under **+ > Customize** and connected to your sandbox environment.
3. Paste the bootstrap prompt from `prompt.md` (adjusting the target company ID, name, and reference company if needed).
4. Review the baseline findings and answer the single consolidated decision prompt (scope, currencies, calendar, chart of accounts, workspace location, and whether sandbox test posting is authorized).
5. Monitor progress in the live Excel control workbook and self-contained HTML dashboard as the orchestrator steps through `W10`–`W70` and the independent validator records `E2`/`E3` readback evidence.
6. Review the final health check (`W99`), readiness verdict, Word report, and validated PDF copy in your workspace.

## Expected output

A complete, evidence-backed Dynamics 365 Finance legal-entity implementation and governance package:

- **Configured sandbox legal entity** (`W10`–`W70`) with verified ledger association, number sequences, GL journals, AP/AR groups and posting profiles, fictitious sandbox bank account, and demo sales tax codes.
- **Live Excel control workbook** (`11` worksheets: `Overview`, `Run Scope`, `Work Items`, `Blackboard`, `Decisions`, `Evidence Register`, `Validation Tests`, `Defects`, `Agent Check-ins`, `Checkpoints`, and `Dashboard`).
- **Self-contained HTML implementation dashboard** separating configuration progress from independent-validation progress with numerator/denominator counts.
- **Executive readiness report (`.docx` + validated `.pdf`)** stating the exact verdict (`READY FOR THE APPROVED SCOPE`, `NOT READY`, or `VALIDATION INCOMPLETE`), validated workstreams, blockers/waivers, preservation proof that `USMF` and shared definitions were untouched, and links to all evidence items.

![D365 Finance Legal Entity Implementation Skill architecture showing inputs, orchestration core, Finance configuration domains, governance and safeguards with live control plane, and independent validation and outputs](screenshots/01-cowork-output.png "D365 Finance Legal Entity Implementation Skill architecture")

## Companion references in the skill package

The `skill/` folder ships with two companion reference files under `skill/references/` that ground payload construction and validation scoring:

- [`references/implementation-register.md`](skill/references/implementation-register.md) — Canonical work-item register (`W00`–`W99`), state transitions, acceptance test matrix (`A00`–`A99`), evidence codes (`E0`–`E10`), posting-gate checklist, defect severity model (`S1`–`S4`), and verdict rules.
- [`references/dynamics-finance-learnings.md`](skill/references/dynamics-finance-learnings.md) — Field-tested Dynamics 365 Finance OData execution rules covering entity metadata discovery, query-before-retry recovery, identity-only legal-entity creation, business-lookup ledger association, `DataArea` number sequences, pre-seeded blank reference updates, AR parameter form waivers, fictitious bank safeguards, non-statutory demo tax setup, and honest degradation when posting or non-admin form sessions are unavailable.

## Skills used

OOTB: Excel, Word, PDF, Communications

Plugin actions: `dynamics-365-erp/data_find_entity_type`, `dynamics-365-erp/data_get_entity_metadata`, `dynamics-365-erp/data_find_entities_sql`, `dynamics-365-erp/data_create_entities`, `dynamics-365-erp/data_update_entities`

Custom skill: `d365-finance-legal-entity-implementation`

## License

CC-BY-4.0 — see repo `LICENSE`.
