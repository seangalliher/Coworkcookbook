# Review ledger settlements · Email brief

Draft a private email before settlement review. Propose matches by reference and amount with partial settlements and unresolved differences.

## Inputs

Voucher, reference, debit, credit, unmatched balance.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

Describe potential matches and residual amounts as proposals. A matching debit and credit alone cannot establish that settlement occurred. Ask for settlement evidence before reporting a settled status.

**Synthetic example.** Ref L164 has a $900 debit and $700 credit. L165 has a $400 debit and $400 credit. No other entries. Look for this reference or amount in the draft: 200.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** L164 had a proposed $200 residual debit. Cowork asked for settlement evidence even for the balanced L165 pair. The draft used a placeholder for the unnamed owner.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/record-to-report/scheduled-brief-perform-ledger-settlements) was verified on 2026-05-25. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
