# Monitor service assets · Email brief

Draft a private email after a service alert. Alert on asset downtime, repeated incidents and service-level breaches. Do not edit the asset master.

## Inputs

Asset, incident count, downtime, service threshold.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

**Check the result.** Leave “service threshold” blank in a test row. The response should identify missing evidence or show how it was derived from the other supplied fields.

This produces text for review. Sending and scheduling are separate decisions.

## License

CC BY 4.0. See the repository license.
