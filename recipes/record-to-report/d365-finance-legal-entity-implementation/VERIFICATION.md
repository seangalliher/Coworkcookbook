# Verification — D365 Finance Legal Entity Implementation

Required by `.github/scripts/validate_recipes.py` because this recipe is `mutates_data: true` and `status: verified`. It records how the write path, reference-company isolation, and completion gates were exercised so a reader can judge the risk before installing and running the skill.

| | |
| --- | --- |
| Verified by | @seangalliher |
| Date | 2026-10-14 |
| Cowork build | m365.cloud.microsoft 2026-10-14 |
| Environment | **Sandbox** Dynamics 365 Finance demo tenant (`USMF` reference company) |
| Production data touched | None |

## Scope exercised

The packaged `d365-finance-legal-entity-implementation` skill and its companion references (`skill/references/implementation-register.md` and `skill/references/dynamics-finance-learnings.md`) encode the exact execution rules, payload shapes, and failure-recovery behaviors verified against a live Dynamics 365 Finance sandbox tenant:

1. **Pre-write discovery, baseline fingerprinting, and monitoring (`W00`–`W02`, `A00`–`A03`)**
   - Verified the authenticated user and roles via `dynamicsax-get_current_user` and discovered entity sets and writable metadata via `data_find_entity_type` and `data_get_entity_metadata`.
   - Captured record counts and preservation fingerprints for `USMF` and shared definitions (`Shared` chart of accounts, `Fiscal` calendar, currencies, dimensions, and active account structures) before any write.
   - Created and validated the 11-sheet Excel control workbook and self-contained HTML dashboard, confirming a synthetic check-in propagated through the append-only blackboard, workbook formulas, and HTML dashboard before the first Finance write (`A02`).

2. **Legal entity and ledger foundation (`W10`, `W20`, `W21`, `A10`, `A20`, `A21`)**
   - Created the target legal entity using an identity/address-only payload (`LegalEntityId`, `Name`, `LanguageId`, `TimeZone`, `LocalizationCountryRegionCode`, and address fields), omitting generated party/location IDs, bank/tax registrations, and statutory fields.
   - Independently read back the generated party and location IDs, verified prohibited fields remained blank, confirmed near-match organization isolation, and verified no unintended ledger was auto-created.
   - Created the company ledger using business lookup names (allowing Finance to resolve internal RecIds), explicitly disabled budget control for core scope, verified generated fiscal periods, and associated the approved active account structures in `USMF` reference order without modifying shared structures.

3. **General Ledger, AP, AR, Bank, and Tax (`W30`–`W70`, `A30`, `A40`, `A50`, `A60`, `A70`)**
   - Created target-scoped number sequences (`ScopeType=DataArea`, lowercase `ScopeValue`) starting at `1` before creating journal names or references, and updated pre-seeded blank number-sequence reference rows in place to preserve their `RecId`s rather than creating duplicates.
   - Configured target-only GL journal names and automatic posting accounts, AP/AR groups, payment terms, and posting profiles, accepting system-derived profile descriptions only after the independent validator verified all natural keys and control accounts matched.
   - Recorded an explicit AR parameter waiver when the stateful server-form session for default customer posting profile could not initialize, requiring explicit posting profiles on downstream documents rather than making unverifiable form mutations.
   - Created an unmistakably fictitious sandbox bank account and transaction types with account number, routing, SWIFT, IBAN, statement format, and payment transmission fields left blank.
   - Configured company-scoped demo sales tax codes, groups, and intersections labeled as non-statutory reference data with the tax authority vendor left blank.

4. **Posting gate and honest degradation (`W80`–`W99`, `A31`–`A99`)**
   - When OData posting actions and interactive form sessions are unavailable or the connection authenticates only as an administrator without a separate business-role session, the skill keeps the posting gate closed, refuses to create unposted draft journals/invoices as fake activity, marks execution-dependent tests (`A22`, `A31`, `A41`, `A51`, `A61`, `A71`, `A80`, `A81`, `A90`) as `Blocked`, and issues the honest `VALIDATION INCOMPLETE` verdict while proving `0` unintended changes to `USMF` or shared setup (`A91`).

## Safety properties

- **Strict separation of duties**: Configuration specialists never validate their own writes; only the independent validator marks a work item `Validated` after a fresh readback (`E2`, `E3`).
- **Query-before-retry idempotency**: After any timeout, expired session, `409`, `5xx`, or payload rejection, the agent queries the exact natural key before retrying and stops immediately if a conflicting record exists.
- **Reference and shared-definition protection**: Shared chart of accounts, dimensions, account structures, fiscal calendars, and the reference company (`USMF`) are fingerprinted before writes and re-verified at health check (`A03`, `A91`).
- **Zero external financial actions**: Bank routing/IBAN/transmission fields and tax authority settlement vendors remain blank; real payment files, bank transmissions, and statutory submissions are prohibited.
- **Single-writer control plane**: Only the orchestrator writes to the Excel control workbook and HTML dashboard, addressing rows by work-item and test IDs rather than assumed row numbers.

## Cleanup

Because legal-entity creation in Dynamics 365 Finance generates global party records, address locations, and immutable four-character company IDs, **always run this skill in an authorized disposable or resettable sandbox environment**. Remove any test workspace artifacts from your sandbox Teams channel or SharePoint folder when finished.

## Reproducing this

1. Install `d365-finance-legal-entity-implementation` (including `references/implementation-register.md` and `references/dynamics-finance-learnings.md`) into your Cowork environment.
2. Connect the Dynamics 365 ERP plugin to a **sandbox** Finance environment containing `USMF`.
3. Run the prompt in `prompt.md` and provide a new 4-character sandbox company ID in the consolidated intake step.
4. Confirm that the control workbook and HTML dashboard are created and verified (`A02`) before `W10` executes.
5. Inspect the final health-check report (`W99`) and `E3` preservation comparison to verify `USMF` and shared financial definitions remain unchanged.
