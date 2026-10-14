Activate the **d365-finance-legal-entity-implementation** skill for this conversation.

Using the Dynamics 365 ERP plugin against our sandbox environment, execute a guarded legal-entity implementation for a new US demo company named **ACME** (`ACME`) patterned on reference company **USMF**:

1. Discover the connected environment, authenticated user roles, supported Finance operations, existing legal entities, and `USMF` reference configuration (`Shared` chart of accounts, `Fiscal` calendar, `USD` accounting currency, and active account structures).
2. Ask one consolidated question set for any missing business decisions, approvals, or workspace destinations before making any change.
3. Build and verify the live control workbook (`Overview`, `Run Scope`, `Work Items`, `Blackboard`, `Decisions`, `Evidence Register`, `Validation Tests`, `Defects`, `Agent Check-ins`, `Checkpoints`, `Dashboard`) and self-contained HTML dashboard before the first Finance write.
4. Configure and independently validate the legal entity (`W10`), ledger foundation (`W20`, `W21`), General Ledger (`W30`), Accounts Payable (`W40`), Accounts Receivable (`W50`), fictitious sandbox Cash and Bank (`W60`), and non-statutory demo Sales Tax (`W70`) in strict dependency order without modifying `USMF` or shared definitions.
5. Keep the posting gate closed unless all configuration prerequisites (`A10`, `A20`, `A21`, `A30`, and module acceptance checks), posting/form interfaces, and explicit test-posting approvals are verified. If posting or non-admin role sessions are unavailable, degrade honestly (`VALIDATION INCOMPLETE`) without creating unposted draft records.
6. Freeze configuration, run the independent health check (`W99` / `A99`), and publish the readiness verdict, control workbook, HTML dashboard, Word readiness report, and validated PDF copy.
