# Review asset retirement candidates · Email brief

Draft a private email before disposal review. Queue retirement candidates with last use, remaining value and outstanding work orders.

## Inputs

Asset, last use, carrying value, open work order.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

For an open job, pause the retirement recommendation and ask the work order owner to review the job and confirm its status. Never recommend closing or cancelling a job to clear a blocker. Flag missing years instead of inferring dates.

**Synthetic example.** A10 last used Jan 1, $50 carrying value, open job J10. A11 last used Jan 1, zero value, no job. Look for this reference or amount in the draft: J10.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** Cowork paused the retirement recommendation for A10 and requested owner review of J10 and confirmation of the missing years. The draft used a placeholder for the unnamed owner.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/acquire-to-dispose/scheduled-brief-retire-assets) was verified on 2026-06-01. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
