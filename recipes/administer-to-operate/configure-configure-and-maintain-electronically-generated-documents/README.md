# Configure and maintain electronically generated documents · Field validation

Preview document template and destination changes by company. Preserve the prior version.

## Inputs

Template, document type, approved destination, previous version.

## How to use it

1. Select one company or team and a review period.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Check identifiers against the supplied reference list. Flag duplicates, incompatible values and stale records. A missing reference is unverified. Show the proposed difference per row, then stop at the preview.

## Expected output

A validation table with the supplied value, proposed value, eligibility and reason.

**Check the result.** Leave “previous version” blank in a test row. The response should identify missing evidence or show how it was derived from the other supplied fields.

This stops at the review. No records are changed.

## License

CC BY 4.0. See the repository license.
