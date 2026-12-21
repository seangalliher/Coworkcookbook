# Schedule maintenance jobs · Email brief

Draft a private email before each shift. Daily shift view of overdue jobs, technician availability and parts shortages.

## Inputs

Job, required skill, parts on hand, due time.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

**Synthetic example.** J16 due Dec 17 at noon requires welding and a missing seal. J17 due Dec 21 needs wiring and has all parts. Both skills are available. Look for this reference or amount in the draft: J16.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** J16 is overdue and missing a seal. J17 has parts.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/acquire-to-dispose/scheduled-brief-schedule-maintenance-jobs) was verified on 2026-06-01. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
