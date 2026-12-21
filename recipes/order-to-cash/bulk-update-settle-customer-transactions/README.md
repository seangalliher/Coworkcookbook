# Settle customer transactions · Review checklist

Preview invoice and receipt matches with currency, discounts and disputed balances.

## Inputs

Receipt, invoice, unpaid amount, disputed amount, match status.

## How to use it

1. Select one company or team and a review period.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Separate items ready for human review from exceptions. For each exception give the missing evidence, who should check it and what would resolve it. Never infer authorization from a completed field.

## Expected output

A review queue with the blocker, required evidence and accountable role.

**Check the result.** Leave “match status” blank in a test row. The response should identify missing evidence or show how it was derived from the other supplied fields.

This stops at the review. No records are changed.

## License

CC BY 4.0. See the repository license.
