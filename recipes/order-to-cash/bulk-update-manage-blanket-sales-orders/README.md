# Manage blanket sales orders · Field validation

Compare agreement, customer, validity dates and remaining commitment. Flag conflicts with releases.

## Inputs

Agreement, validity period, proposed limit, existing commitments.

## How to use it

1. Select one company or team and a review period.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Check identifiers against the supplied reference list. Flag duplicates, incompatible values and stale records. A missing reference is unverified. Show the proposed difference per row, then stop at the preview.

## Expected output

A validation table with the supplied value, proposed value, eligibility and reason.

**Check the result.** Leave “existing commitments” blank in a test row. The response should identify missing evidence or show how it was derived from the other supplied fields.

This stops at the review. No records are changed.

## License

CC BY 4.0. See the repository license.
