# Analyze maintenance costs · Email brief

Draft a private email weekly. Weekly maintenance spend by asset against budget. Separate emergency costs from other spending.

## Inputs

Asset, planned cost, actual cost, emergency work.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

Report actual spend and variance by asset. Subtract documented emergency costs and label the remainder non-emergency. Only call costs planned if the rows explicitly classify them that way.

**Synthetic example.** Pump P5 budget $500 and actual $650 including $200 emergency work. Pump P6 budget $200 and actual $200, no emergencies. Look for this reference or amount in the draft: 150.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** P5 was $150 over budget. Cowork classified $200 as emergency and $450 as non-emergency, leaving planned status unknown. The draft used a placeholder for the unnamed owner.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/acquire-to-dispose/scheduled-brief-analyze-maintenance-costs) was verified on 2026-05-25. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
