# Find period close blockers · Email brief

Draft a private email during the close window. List overdue close tasks, their owners and the dependencies holding them up. Separate completed work from open blockers.

## Inputs

Company, task, owner, deadline, blocking dependency.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

**Synthetic example.** C163 due Dec 17 is blocked by a missing reconciliation, owner GL team. C164 due Dec 17 is complete. Look for this reference or amount in the draft: C163.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** C163 overdue due to missing GL reconciliation. C164 complete.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/record-to-report/scheduled-brief-close-periods) was verified on 2026-05-25. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
