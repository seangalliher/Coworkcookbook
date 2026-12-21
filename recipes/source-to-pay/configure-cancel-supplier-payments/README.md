# Review supplier payment cancellations

Check payment state, bank acknowledgment and approval history. Prepare a cancellation review only.

## Inputs

Payment reference, processing state, bank acknowledgment, cancellation eligibility.

## How to use it

1. Select one company or team and a review period.
2. Attach a relevant workbook or paste example rows with the prompt in `prompt.md`.
3. Separate items ready for human review from exceptions. For each exception give the missing evidence, who should check it and what would resolve it. Never infer authorization from a completed field.

## Expected output

A review queue with the blocker, required evidence and accountable role.

**Synthetic example.** PAY-7 has a bank acknowledgment but no confirmed cancellation state. Mark it for treasury review and leave the payment unchanged.

This stops at the review. No records are changed.

## License

CC BY 4.0. See the repository license.
