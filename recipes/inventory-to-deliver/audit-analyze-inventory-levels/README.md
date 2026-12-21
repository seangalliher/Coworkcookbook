# Inventory completeness audit

Check warehouse on-hand records for missing fields, stale costs and unusual balances.

## How to use it

Enable Dynamics 365 ERP apps in Copilot Cowork and select a demo environment. Confirm the legal entity is USMF before running the prompt. Review the Summary sheet alongside the warehouse rows and the five categories of findings. Check the dates and rules on the Notes sheet before acting.

## Verification

An agent ran this recipe in Copilot Cowork on 20 December 2026 with read-only access to USMF demo data. It confirmed the company name as Contoso USMF after an initial name mismatch. The date in the suggested filename is a label only.

**Observed result.** The eight-sheet workbook flagged 461 findings on 297 of 323 warehouse records. A record can trigger multiple checks.

**Reconciliation.** The record count matched an independent query. Physical quantity matched the site totals. Warehouse availability was 101 units lower, traced to reservations without warehouse assignments.

**Limitations.** The audit used cost dates because last movement dates were unavailable. The FY2017 cutoff, large-quantity threshold and warehouse requirements were assumptions. Optional blanks and planning limits are review flags, not confirmed policy breaches.

## License

CC BY 4.0. See the repository license.
