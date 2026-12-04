# Unresolved issues

These issues are known from the current prototype and static review. This
document is intentionally explicit; closing an item requires implementation,
validation, and human review.

## Blocking before any production exposure

1. **Authentication is absent.** The API has only an offline `/healthz`
   endpoint; it must not be exposed as a business API.
2. **Authorization and tenant isolation are absent.** Subscription organization
   IDs are caller-provided in-memory labels, not authenticated identities or an
   authorization boundary.
3. **Persistence is only partial.** An explicitly constructed SQLite store can
   persist monitoring block hashes and alerts, but subscriptions, usage,
   reports, review history, schema migrations, retention, backup, restore, and
   deletion policies are not implemented. Without that opt-in store, monitoring
   state is process-local.
4. **No API/business routes exist.** Wallet management, alerts, reporting,
   analysis, and subscription controls are not exposed through authenticated
   FastAPI endpoints.
5. **No production deployment target or configuration exists.** Hosting,
   TLS, network policy, secret manager, backups, observability, and operator
   responsibilities remain undecided.
6. **No approved RPC integration test has run.** The testnet procedure is
   documented but not executed; no RPC was contacted.

## Monitoring and detection

7. **Reorganization handling is shallow.** SQLite can persist current
   canonical hashes and alerts when explicitly enabled, but there is no durable
   cursor/checkpoint policy or deep-reorganization/provider-disagreement
   reconciliation.
8. **Confirmation depth is configurable, not protocol finality.** The current
   status label means configured depth was met; it does not prove irreversible
   settlement. Deep reorganizations and provider disagreement need additional
   handling.
9. **Initial scan defaults to the current safe head.** Historical backfill
   requires explicit `MONITOR_START_BLOCK`; retention, pagination, and
   provider-specific log limits are not yet managed.
10. **Event coverage is intentionally partial.** Only recognized event
    signatures are monitored. Nonstandard ownership, role, proxy, custom
    permission, and token implementations may not be detected.
11. **Current allowance state is not queried.** Approval events are observed,
    but historical/current allowance reconciliation and NFT approval state
    snapshots are not implemented.
12. **Transaction pattern thresholds are generic.** No per-wallet baseline,
    calibrated false-positive analysis, rule versioning, or contract risk
    bytecode analysis exists.
13. **Threat intelligence is caller-supplied only.** No external source is
    contacted; there is no source review workflow, freshness validation,
    attribution policy, or false-positive appeal process.
14. **RPC retry handling catches broad exceptions.** Review exception
    classification and provider-specific retry-after behavior before
    production.

## AI, subscriptions, and frontend

15. **No AI provider is implemented.** Analysis is deterministic offline by
    default. Regex screening does not guarantee rejection of every prompt
    injection; provider integration needs a threat model and adversarial tests.
16. **AI output has no persistence or independent provenance store.** It is an
    advisory response only and is not a verified fact.
17. **Subscription and payment logic is demonstrative.** Entitlements and
    usage counters are in memory; there is no pricing, billing, payment
    processing, identity, or entitlement reconciliation.
18. **Frontend dependencies are not locked.** `web/package.json` pins direct
    dependencies, but a package lock was not generated because dependency
    installation was not approved. Frontend typecheck/build and runtime
    compatibility have not been verified.
19. **Prototype CSP allows inline scripts.** This is not a production-hardened
    policy; use a reviewed nonce/hash strategy compatible with the selected
    Next.js deployment.
20. **Dashboard values are mock-only and static.** No frontend-to-backend data
    integration, browser security testing, or complete accessibility review
    has been performed.
21. **CSV export is mock-only.** Production exports need server-side
    authorization, audit logging, retention controls, comprehensive formula
    neutralization, and export abuse limits.

## Validation and GitHub controls

22. **Automated tests have not run here.** Python `web3` and `pytest` are not
    installed. Dependencies were not installed by design; the test workflow is
    configured but has not run.
23. **Static analysis workflows have not run.** CodeQL, Bandit, and pip-audit
    results are pending a future approved CI run.
24. **Frontend build/tests have not run.** No lockfile or frontend test runner
    exists; browser coverage and mobile-device testing remain pending.
25. **Native GitHub security settings are not enabled by repository files.**
    An authorized maintainer must review secret scanning, push protection,
    Dependabot alerts, branch protection, review requirements, and Actions
    defaults in GitHub settings; see [SECURITY_SETTINGS.md](SECURITY_SETTINGS.md).
26. **Android Termux has not been validated.** Current CI targets Ubuntu only.
27. **No release approval exists.** Nothing has been deployed or published.
