# Investigate unmatched bank entries

Identify unmatched statement lines by reference, amount and age. Distinguish timing differences from duplicates.

## Inputs

Bank reference, statement amount, ledger amount, age, match exception.

## How to use it

1. Select one company or team and a review period.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Keep periods, currencies and units separate. Identify the comparison baseline, show your calculation and distinguish observations from possible causes. Never treat missing values as zero.

## Expected output

A comparison table with evidence for each difference.

**Check the result.** Leave “match exception” blank in a test row. The response should identify missing evidence or show how it was derived from the other supplied fields.

This stops at the review. No records are changed.

## License

CC BY 4.0. See the repository license.
