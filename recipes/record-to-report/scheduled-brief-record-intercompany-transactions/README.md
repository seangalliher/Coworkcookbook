# Record intercompany transactions · Email brief

Draft a private email after intercompany import. Match reciprocal entries by entity, currency and reference. Escalate one-sided differences.

## Inputs

Originating entity, counterparty, reference, reciprocal amount, currency.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

**Synthetic example.** Entity A recorded reference IC178 for USD 800 against B. B recorded USD 600 for the same reference. No other entries. Look for this reference or amount in the draft: 200.

This produces text for review. Sending and scheduling are separate decisions.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/record-to-report/scheduled-brief-record-intercompany-transactions) was verified on 2026-05-25. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
