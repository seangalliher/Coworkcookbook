# Develop maintenance strategy · Email brief

Draft a private email monthly. Propose maintenance intervals from failure history and usage. Show expected downtime.

## Inputs

Asset, service interval, breakdown count, hours lost.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

**Synthetic example.** M9 has 3 failures and 14 hours lost on a 90-day interval. M8 has zero failures and no hours lost on the same interval. Look for this reference or amount in the draft: M9.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** M9 had three failures and 14 hours lost. Requested usage before predicting downtime.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/acquire-to-dispose/scheduled-brief-develop-maintenance-strategy) was verified on 2026-06-01. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
