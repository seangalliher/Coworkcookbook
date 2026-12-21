# Active supplier spend report

Compare posted invoices by supplier and vendor group for the latest month with activity.

## How to use it

Enable Dynamics 365 ERP apps in Copilot Cowork and select a demo environment. Confirm the legal entity is USMF before running the prompt. Specify the latest calendar month with posted invoices, including partial months. Ask for up to ten active suppliers ranked by total invoice value. Confirm the date field and how supplier holds should be treated.

## Verification

An agent ran this recipe in Copilot Cowork on 20 December 2026 with read-only access to USMF demo data. It confirmed the company name as Contoso USMF after an initial name mismatch. The date in the suggested filename is a label only.

**Observed result.** The first response used a full fiscal year and ranked invoices. After clarification, the Summary, Detail and Top10 sheets covered February 2026 through the latest posting on 6 February. Only one supplier qualified across two invoices.

**Reconciliation.** Both vouchers matched the separate vendor transaction query one to one. Row counts and amounts agreed.

**Limitations.** The small sample did not exercise a full top ten. Current hold status stood in for historical status. Department data was missing. The prompt needs the period and ranking clarification above.

## License

CC BY 4.0. See the repository license.
