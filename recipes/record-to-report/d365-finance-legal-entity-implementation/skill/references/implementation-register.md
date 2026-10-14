# Implementation Register and Validation Model

Use this reference to create the work-item register, dependency graph, validation
matrix, dashboard metrics, and readiness verdict.

## Work Items

| ID | Work item | Dependencies | Typical owner |
| --- | --- | --- | --- |
| W00 | Brief, approvals, safeguards, and recovery baseline | None | Orchestrator |
| W01 | Blackboard, workbook, dashboard, evidence, and checkpoint path | W00 | Dashboard agent |
| W02 | Shared/reference/other-company impact baseline | W00 | Orchestrator |
| W10 | Legal-entity foundation | W00, W01, W02 | Legal entity agent |
| W20 | Ledger, currencies, calendar, periods, and exchange framework | W10, W02 | Ledger agent |
| W21 | Chart, main accounts, dimensions, structures, and rules | W20, W02 | Ledger agent |
| W30 | General ledger operations and reporting foundation | W21 | GL agent |
| W40 | Accounts payable core | W30 and applicable W70 design | AP agent |
| W50 | Accounts receivable core | W30 and applicable W70 design | AR agent |
| W60 | Cash and bank core | W30 | Bank agent |
| W70 | Applicable tax and localization | W10, W21, approved AP/AR tax design | Tax agent |
| W80 | Financial reporting and reconciliations | W30, W40, W50, W60, W70 | GL/reporting agent |
| W90 | Access and financial controls | Configured modules and role design | Validator |
| W95 | Test cleanup, reversal, retest, and regression | Posting gate and posting tests | Validator |
| W99 | Independent health check and readiness report | Freeze and all available validation | Health-check agent |

## Work-Item States

Primary sequence:

`Not started -> Ready -> In progress -> Configured -> Awaiting validation -> Validated`

Additional states:

- Blocked.
- Failed.
- Not applicable, with approved reason.

Only the independent validator marks configuration items Validated.

## Acceptance Tests

| Test | Requirement |
| --- | --- |
| A00 | Approved scope, decisions, exclusions, and safeguards |
| A01 | Access, capability, target, duplicate, idempotency, and recovery checks |
| A02 | Agent update persists and appears in both dashboard views |
| A03 | Shared/reference/other-company pre-change baseline |
| A10 | Legal-entity identity, address, country, and approved registrations |
| A20 | Ledger, currencies, calendar, periods, and ledger association |
| A21 | Chart, accounts, dimensions, active structures, and rules |
| A22 | Valid/invalid combinations and posting-period restrictions |
| A23 | Foreign-currency setup and posting, when applicable |
| A30 | Journals, sequences, assignments, automatic accounts, and retained earnings |
| A31 | Balanced journal, rejection controls, and linked reversal |
| A40 | AP parameters, groups, profiles, terms, methods, and sequences |
| A41 | Vendor invoice, payment journal, settlement, and AP-to-ledger evidence |
| A50 | AR parameters, groups, profiles, terms, and sequences |
| A51 | Customer invoice, receipt, settlement, and AR-to-ledger evidence |
| A60 | Bank parameters, safe bank record, mappings, and controls |
| A61 | Bank transaction and zero-difference reconciliation without transmission |
| A70 | Approved tax/localization configuration and account mappings |
| A71 | Tax calculation, posting, reporting, and settlement when applicable |
| A80 | Trial balance and required basic financial reports |
| A81 | AP, AR, bank, and tax-to-ledger reconciliations |
| A90 | Authorized business-role access and negative control enforcement |
| A91 | No unintended shared, reference-company, or other-company impact |
| A92 | Approved reversal/retention, cleanup, and no external action |
| A99 | Fresh readback, evidence consistency, and readiness gates |

## Test Result Rules

- **Pass**: every expectation is met with complete independent evidence.
- **Fail**: an executed test misses a mandatory expectation; open a defect.
- **Blocked**: capability, prerequisite, approval, data, or access prevents the
  test.
- **Not tested**: in-scope test was not executed; it receives no pass credit.
- **Not applicable**: allowed only with an approved scope reason.

## Evidence Types

| Code | Evidence |
| --- | --- |
| E0 | Approved requirement, decision, and authorization references |
| E1 | Timestamped environment, access, capability, duplicate, and recovery baseline |
| E2 | Timestamped configuration readback showing environment and company |
| E3 | Before/after shared, reference-company, and cross-company comparison |
| E4 | Journal, document, voucher, settlement, and reversal identifiers |
| E5 | Reports, calculations, and reconciliation schedules |
| E6 | Approved role matrix and positive/negative access results |
| E7 | Posting authorization, test data, and reversal/retention plan |
| E8 | Blackboard/dashboard update, refresh, and links |
| E9 | Defect, correction, retest, and regression history |
| E10 | Cleanup and no-external-action proof |

## Posting Gate

The gate opens only when:

1. The environment, company, scenario, date, amount, test data, and retention or
   reversal approach are explicit.
2. Production testing, if any, has separate authorization.
3. The target is reverified immediately before posting.
4. A10, A20, A21, A30, and applicable module configuration tests pass.
5. Required posting profiles, accounts, dimensions, tax groups, bank account, and
   open periods are independently read back.
6. Posting, settlement, reversal, reporting, and reconciliation interfaces are
   available.
7. External dispatch, transmission, payment, and submission remain disabled.
8. A genuine business-role test session is available when role testing is
   mandatory.

If any condition fails, the gate is Blocked.

## Defect Severity

- **S1 Critical**: integrity, compliance, wrong-company, shared-impact, or
  external-action risk. Stop work; readiness is blocked.
- **S2 High**: mandatory process, accounting, tax, reconciliation, reporting, or
  control failure. Readiness is blocked.
- **S3 Medium**: limited impact or workaround. Blocks the mapped criterion unless
  explicitly accepted.
- **S4 Low**: cosmetic or documentation issue. Track unless it affects evidence
  or control.

Preserve failed evidence. Implementers fix; the independent validator retests and
closes.

## Progress Calculation

- Configuration numerator: applicable work items in Configured, Awaiting
  validation, or Validated.
- Validation numerator: applicable work items in Validated.
- Denominator: approved applicable work items.
- Blocked, Failed, Not tested, and pending items never count as passed.
- Show the numerator and denominator, not only a percentage.

## Final Verdict

- **READY FOR THE APPROVED SCOPE**: every mandatory test passes, evidence and
  approvals exist, and no blocking defect remains.
- **NOT READY**: a mandatory test fails or a blocking defect remains.
- **VALIDATION INCOMPLETE**: a required test, approval, interface, role session,
  or evidence item remains Blocked or Not tested without a proven configuration
  failure.
