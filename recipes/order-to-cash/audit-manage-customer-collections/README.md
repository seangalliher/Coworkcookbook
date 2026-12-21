# Customer collections audit

Review open receivables, overdue balances and collections cases in an Excel workbook.

## How to use it

Enable Dynamics 365 ERP apps in Copilot Cowork and select a demo environment. Confirm the legal entity is USMF before running the prompt. Choose an as-of date and supply your aging and escalation rules. Check the five findings tabs against Summary and read Scope and Method.

## Verification

An agent ran this recipe in Copilot Cowork on 20 December 2026 with read-only access to USMF demo data. It confirmed the company name as Contoso USMF after an initial name mismatch. The date in the suggested filename is a label only.

**Observed result.** The seven-sheet workbook covered 2,935 open transactions and 13 visible cases. After a follow-up check of the saved workbook, the five categories totaled 7,026 findings. Each transaction can have several findings.

**Reconciliation.** A separate aggregate query and a breakdown by transaction type matched the row count and gross value. The comparison caught a fully settled transaction still marked open, which the final review included.

**Limitations.** The saved case view may exclude cases. Aging and follow-up thresholds were test assumptions because no written collections policy was available. Review each flag before taking action.

## License

CC BY 4.0. See the repository license.
