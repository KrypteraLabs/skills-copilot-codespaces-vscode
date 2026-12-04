# Production readiness checklist

**Current outcome: NOT READY.** Do not deploy or publish until all applicable
blockers are resolved and a maintainer provides explicit approval.

## Product and data

- [ ] Replace mock dashboard data only after an approved, authenticated backend
  is available.
- [ ] Implement durable SQLite (or reviewed production storage), migrations,
  retention, backup, restore, and deletion policies.
- [ ] Define organization ownership and tenant isolation for every wallet,
  alert, report, and usage record.
- [ ] Version detection rules and document false-positive/false-negative
  limitations.

## Authentication and authorization

- [ ] Select and review an authentication mechanism; do not create OAuth/API
  tokens without approval.
- [ ] Implement object-level authorization, tenant isolation, and secure
  session/token handling.
- [ ] Add CSRF/CORS controls as appropriate for the deployed API/web topology.
- [ ] Require authorization for exports, administrative settings, and
  subscription updates.

## Blockchain integrity

- [ ] Run the approved Base Sepolia test plan with verified RPC chain ID.
- [ ] Persist scan cursors, event identities, parent hashes, and rollback state.
- [ ] Define finality/reorganization policy per network and test deep
  reorganizations and provider disagreement.
- [ ] Test provider timeouts, rate limits, malformed responses, and chain
  outages without losing or duplicating evidence.
- [ ] Confirm production monitor access is read-only and contains no signer or
  transaction-submission method.

## AI and threat intelligence

- [ ] Keep AI disabled unless a provider, privacy review, retention, and data
  processing terms are approved.
- [ ] Verify prompt-injection isolation and sensitive-data minimization with
  adversarial tests.
- [ ] Ensure provider has no shell, wallet, signing, transaction, account
  management, or other action-capable tools.
- [ ] Establish an explicit source allowlist, provenance, freshness, and
  correction process for malicious-address intelligence.

## Supply chain and operations

- [ ] Generate and review Python/npm lockfiles after explicit dependency
  installation approval.
- [ ] Run pytest, frontend typecheck/build, Bandit, pip-audit, npm audit, and
  CodeQL on the exact candidate commit.
- [ ] Review all direct/transitive dependency advisories and action SHA pins.
- [ ] Enable the manual GitHub controls in
  [SECURITY_SETTINGS.md](SECURITY_SETTINGS.md).
- [ ] Configure TLS, host/network restrictions, monitoring, alerting, backups,
  and least-privilege service identities for the selected hosting platform.
- [ ] Harden the dashboard CSP (remove prototype inline-script allowance) and
  complete accessibility/responsive browser testing.
- [ ] Review log redaction, privacy, retention, incident response, and rollback
  procedures with operators.
- [ ] Obtain explicit human security and release approval.

## Approval record

Record reviewer, approval date, target environment, artifact digest, test and
scan results, unresolved accepted risks, rollback owner, and authorization
reference before deployment. No approval is recorded in this repository.
