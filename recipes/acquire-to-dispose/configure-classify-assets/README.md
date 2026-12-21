# Classify assets · Field validation

Preview asset ID, old group and proposed group. Reject unknown groups and flag accounting implications.

## Inputs

Asset ID, current group, proposed group, group eligibility.

## How to use it

1. Select one company or team and a review period.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Check identifiers against the supplied reference list. Flag duplicates, incompatible values and stale records. A missing reference is unverified. Show the proposed difference per row, then stop at the preview.

## Expected output

A validation table with the supplied value, proposed value, eligibility and reason.

**Synthetic example.** AS-12 appears twice with different proposed groups. Flag both rows for the asset owner.

This stops at the review. No records are changed.

## License

CC BY 4.0. See the repository license.
