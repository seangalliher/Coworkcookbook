# Dynamics 365 Finance Execution Learnings

Read this before preparing or executing any Finance payload.

## Entity Discovery and Metadata

- Find the entity set first. Never infer the plural OData name.
- Read metadata before every query, create, update, or delete.
- SQL reads use entity-set names, explicit table/column aliases, and selected
  fields. Never use `SELECT *`.
- Metadata can expose internal or calculated fields that the OData create type
  still rejects. Prefer business lookup fields over RecIds.
- If a field is rejected, query the natural key again. Make at most one
  metadata-grounded correction and do not broaden the payload.
- Pass enum symbols, not numeric values, in create/update payloads. Numeric enum
  values remain useful for SQL filters and readback.
- Finance may normalize `dataAreaId`, company, or DataArea scope values to lower
  case. Compare case-insensitively while preserving the canonical company ID in
  user-facing records.

## Query-Before-Retry

After timeout, expired session, 409, 5xx, or payload rejection:

1. Reinitialize the Finance connection when required.
2. Query the exact natural key.
3. If the intended record exists exactly, treat the operation as successful.
4. If absent, retry once with the corrected, previously approved payload.
5. If present but different, stop. Never overwrite or delete automatically.

Record no-write rejections and session failures separately from successful
configuration changes.

## Legal Entities

- Company ID is immutable and usually limited to four characters.
- A legal-entity create can generate a global party, address location, and consume
  shared number sequences.
- Safe creates use approved identity, language, time zone, localization strategy,
  address, country, and address purpose only.
- Omit generated party/location IDs, registrations, VAT/tax IDs, bank details,
  contacts, classifications, capital, legal representatives, and derived address
  fields.
- Check exact ID, fuzzy name, organization-name near matches, and address
  duplicates.
- After create, read back the generated IDs, blank prohibited fields, near-match
  isolation, and ledger absence.

## Ledgers

- Ledger metadata may list internal RecId fields as required, while the public
  create type rejects them. Use business lookup names and let Finance resolve
  RecIds, then verify them on readback.
- Set currencies before any source document exists; changing them later can be
  restricted.
- If budgeting is excluded, explicitly disable budget control even when the
  reference company enables it.
- A budget exchange-rate type may remain as a lookup without enabling budget
  control.
- Create the ledger without account structures when the structure slots can be
  updated separately.
- After ledger creation, verify generated fiscal years/periods before any
  posting.
- Associate existing active structures; do not reactivate or edit shared
  definitions.

## Number Sequences and References

- Create target-scoped sequences before references or journal names.
- Use unique codes and formats. Start unused demo sequences at 1.
- Never copy a used source-company sequence's `Next` value.
- Never reset or delete a sequence after it allocates a number.
- DataArea-scoped sequences normally use `ScopeType=DataArea`,
  `ScopeValue=<lowercase company>`, and `Company=<company>`.
- Finance derives the annotated format from `Format`; verify it.
- Number-sequence reference rows are often pre-seeded with blank codes. Read the
  key first. Update an existing blank row and preserve its RecId; do not create a
  duplicate.
- A new legal entity can have a mix of pre-seeded references and absent
  references. Decide create versus update per natural key.

## Posting Profiles and Derived Descriptions

- Header and line descriptions can be system-derived from the profile header.
- A derived description may be accepted only when the independent validator
  confirms that keys, account codes, group values, summary/settlement accounts,
  and all control behavior remain exact.
- Do not repeatedly patch a derived display field.

## Accounts Receivable Parameter Waiver

- The default customer posting profile may be form-only.
- If the stateful form session cannot be independently initialized, do not leave
  the process half-configured and do not make an unverifiable form change.
- An approved waiver can leave the parameter blank only when every future
  invoice and payment record explicitly supplies the posting profile and the
  validator checks it before posting.

## Bank Setup

- Make demo bank names unmistakably fictitious.
- Use only approved currency and ledger account semantics from the reference
  company.
- Leave account number, routing, SWIFT, IBAN, QR-IBAN, direct-debit IDs, company
  bank identifiers, statement formats, matching rules, payment formats, address,
  and contacts blank.
- Basic manual reconciliation does not require dormant LC/LG document-posting
  records.
- Deposit/payment transaction types can omit a main account when the bank account
  supplies the posting account; fee, NSF, and interest types need approved
  accounts.

## Tax Setup

- Tax configuration is company-specific, but referenced main accounts can be
  shared.
- Copy only the approved authority, settlement-period range, posting group, code,
  value, sales-tax group, item group, and their exact intersection.
- Label the rate as reference-company demo data, not current statutory guidance.
- Do not extend reference periods into a new year without explicit approval.
- Keep authority vendor and statutory ID blank when settlement/payment is
  excluded.
- Some tax-code fields, such as report layout, may be unavailable on create. If
  the field is rejected, query the absent key, omit only that field, and verify
  that the default equals the approved source.
- Header creates may surface placeholder child rows. Verify exact natural keys
  and replace only with approved child records.

## Interactive Forms and Posting Capability

- Form tools share a stateful session and cannot run in parallel.
- Serialize every form operation.
- If the form session cannot initialize, do not keep retrying the same call.
- Action discovery can return no supported posting, reversal, settlement,
  reporting, or reconciliation action.
- `IsPosted` fields on journal and invoice entities are read-only and are not a
  substitute for a posting action.
- When posting and form interfaces are unavailable, do not create unposted drafts
  merely to appear productive. They do not prove posting, rejection,
  reconciliation, reversal, or role enforcement and create cleanup risk.
- Mark the mandatory execution tests Blocked and use the
  `VALIDATION INCOMPLETE` verdict unless a separate configuration failure exists.

## Business-Role Validation

- Enabled non-admin users and role assignments can be inspected read-only.
- Absence of organization-restriction rows is not proof of a successful
  business-role transaction.
- Do not claim role readiness when the connection authenticates only as an
  administrator or cannot establish/impersonate the business-user session.

## Monitoring and Reports

- Use a single writer for the workbook.
- Do not assume object-key insertion order equals worksheet column order; read
  headers after table creation.
- Update validation rows by Test ID, not row number.
- Independently scan evidence alignment before final health check.
- Refresh the HTML dashboard from the current live workbook, not an old local
  workbook snapshot.
- Live Word headers can introduce package-validation warnings. Avoid them unless
  verified. Always validate the Word package and rendered pages; provide a
  validated PDF copy when an unrecoverable Word package warning remains.
