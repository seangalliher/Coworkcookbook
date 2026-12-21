# Manage accruals · Email brief

Draft a private email during close. Flag missing accrual support, scheduled reversals and unusual movements at close.

## Inputs

Account, support reference, accrued amount, reversal date.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

Quote incomplete dates as supplied. If a reversal date lacks a year, explicitly flag the missing year and ask the owner to confirm it. Never infer it from the reporting window.

**Synthetic example.** Accrual A176 has $500 on account 810 with no support or reversal date. A177 is documented with a Jan 1 reversal. Look for this reference or amount in the draft: A176.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** A176 lacked support and a reversal date. Cowork requested the missing year for A177 without assuming it. The draft used a placeholder for the unnamed owner.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/record-to-report/scheduled-brief-manage-accruals) was verified on 2026-05-25. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
