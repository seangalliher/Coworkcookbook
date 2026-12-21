# Investigate unmatched bank entries · Email brief

Draft a private email after statement import. Identify unmatched statement lines by reference, amount and age. Distinguish timing differences from duplicates.

## Inputs

Bank reference, statement amount, ledger amount, age, match exception.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

**Synthetic example.** B174 for $300 is 8 days old and has no ledger entry. B175 for $250 matches the ledger at $250. No pending imports. Look for this reference or amount in the draft: B174.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** B174 unmatched for eight days at $300. B175 reconciled.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/record-to-report/scheduled-brief-reconcile-bank-accounts) was verified on 2026-05-25. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
