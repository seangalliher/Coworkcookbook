# Record fixed asset acquisitions · Email brief

Draft a private email after receiving. Find received assets missing an acquisition record. Show invoice and asset references.

## Inputs

Asset tag, receipt ID, invoice, acquisition voucher.

## How to use it

1. Choose the reader, reporting period and time zone.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Lead with the most consequential exception. Cite the affected reference and quantify its impact when possible. If there are no exceptions, state what you checked. Identify missing inputs separately. Do not create a mailbox draft.

## Expected output

A subject line, a concise exception summary and one next step per unresolved item.

Treat a missing voucher as a gap in the evidence. Ask the owner to check for an existing posting by asset, receipt and invoice before considering any new entry. Do not assume the acquisition is unposted.

**Synthetic example.** A3 received on R3 against I3 has no voucher. A4 on R4 against I4 has voucher V4. Look for this reference or amount in the draft: A3.

This produces text for review. Sending and scheduling are separate decisions.

## Verification

An agent tested this prompt in Copilot Cowork on 20 December 2026 using the fictional rows above. The audience was the Blue Team owner at Demo North for 1–18 December 2026, Mountain Time. The test covered the draft only. ERP access, sending and scheduling were outside its scope.

**Observed result.** A3 lacked a voucher. Cowork requested a check for an existing posting against R3 and I3 before any new entry. The draft used a placeholder for the unnamed owner.

## Version history

[Version 1.0.0](https://github.com/seangalliher/Coworkcookbook/tree/5ccfe0d426c18c1509067f6fdc3f82966ec0e05b/recipes/acquire-to-dispose/scheduled-brief-record-fixed-asset-acquisitions) was verified on 2026-06-01. Its evidence applies only to that version.

## License

CC BY 4.0. See the repository license.
