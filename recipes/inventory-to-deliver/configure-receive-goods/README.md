# Receive goods · Review checklist

Match purchase order lines to received quantities, lots and discrepancies. Preview a receipt for review.

## Inputs

Order line, ordered quantity, received quantity, variance, lot.

## How to use it

1. Select one company or team and a review period.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Separate items ready for human review from exceptions. For each exception give the missing evidence, who should check it and what would resolve it. Never infer authorization from a completed field.

## Expected output

A review queue with the blocker, required evidence and accountable role.

**Synthetic example.** Order line 3 shows 12 ordered and 10 received. Route the two-unit shortage to receiving for review.

This stops at the review. No records are changed.

## License

CC BY 4.0. See the repository license.
