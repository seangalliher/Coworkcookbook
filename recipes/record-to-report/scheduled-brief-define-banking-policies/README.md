# Define banking policies · Email brief

Draft a private email at policy review. Compare current controls with approved banking policy. Flag exceptions without changing access.

## Inputs

Control, approved rule, observed exception, policy owner.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

If approval is missing, confirm release status. For an unreleased batch, recommend holding it until all required approvals are recorded. If already released, recommend escalating a control exception to the policy owner. Never recommend retrospective approval. If status is unknown, present both paths.

**Synthetic example.** Policy P166 requires two approvals. Batch B166 has one and B167 has two. Treasury owns the control. Look for this reference or amount in the draft: B166.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** B166 had one of two approvals. Cowork recommended a hold if unreleased or escalation to Treasury if released. It rejected retrospective approval. The draft used a placeholder for the unnamed owner.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/record-to-report/scheduled-brief-define-banking-policies) was verified on 2026-05-25. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
