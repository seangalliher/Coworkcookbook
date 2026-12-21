# Check asset lease installments · Email brief

Draft a private email before lease due dates. Flag lease installments due, missing invoices and payments already in progress by agreement.

## Inputs

Agreement, installment date, amount due, payment state.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

**Synthetic example.** Lease L208 is due Dec 19 for $550 without a matching invoice or payment. L209 has a matched invoice and payment in progress. Look for this reference or amount in the draft: L208.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** L208 due Dec 19 for $550 without invoice. L209 payment in progress.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/acquire-to-dispose/scheduled-brief-make-payments-on-asset-leases) was verified on 2026-06-01. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
