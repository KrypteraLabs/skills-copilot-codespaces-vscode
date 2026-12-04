# Kryptera Sentinel development roadmap

This roadmap sequences the MVP while preserving the read-only, human-reviewed
security boundaries. No phase authorizes automatic deployment, transaction
signing, or connection to an external AI, payment, or identity service.

## Phase 0 — Architecture and guardrails

- [x] Define the MVP scope, module boundaries, proposed repository structure,
  security rules, and initial networks.
- [x] Document that this repository is architecture-only; no dependencies or
  external connections are configured.

**Exit criteria:** architecture and development constraints are reviewed by a
human.

## Phase 1 — Local application foundation

- Create the proposed Python package structure and pinned dependency manifest
  after dependency review.
- Add FastAPI application wiring, typed domain records, and SQLite schema
  migrations.
- Establish pytest unit and local-SQLite integration test conventions.
- Verify setup documentation and tests on Linux and Android Termux.

**Exit criteria:** application starts locally without connecting to a chain or
external service; tests use local fixtures only.

## Phase 2 — Read-only Base monitoring

- Implement an injected Web3.py read-only provider interface.
- Validate chain IDs and support Base (`8453`) and Base Sepolia (`84532`).
- Poll configured blocks/logs, normalize records, and persist resumable scan
  cursors.
- Add deterministic provider-mocked tests for gaps, retries, and duplicate
  observations.

**Exit criteria:** monitoring never signs or submits transactions; chain access
is explicit, configurable, and disabled by default.

## Phase 3 — Explainable risk detection

- Add versioned rules for suspicious transaction signals, token approvals,
  ownership/role changes, and recognized proxy upgrades.
- Add contract risk checks with explicit coverage limits and evidence links.
- Persist alert severity, rationale, provenance, and review status.

**Exit criteria:** each supported signal is covered by offline tests and
findings distinguish detected evidence from inferred risk.

## Phase 4 — API, reporting, and subscription entitlements

- Expose validated, paginated FastAPI endpoints for targets, findings, alerts,
  reports, and entitlements.
- Add tenant-aware authorization before any multi-user deployment.
- Export incident evidence in JSON and CSV with safe output encoding.
- Implement plan and feature-entitlement evaluation without payment processing.

**Exit criteria:** API tests use local storage; report exports omit secrets and
handle untrusted chain text safely.

## Phase 5 — AI-assisted analysis

- Define an analysis-provider interface and begin with deterministic/offline
  test doubles.
- Minimize evidence supplied for analysis and store output separately with
  model/configuration provenance, uncertainty, and human-review status.
- Add tests that ensure analysis cannot invoke transaction, account, or
  destructive operations.

**Exit criteria:** no external AI service is enabled by default; all generated
content is advisory and evidence-linked.

## Phase 6 — Security and release readiness

- Conduct threat modeling, dependency/security review, and privacy/retention
  review.
- Test authorization boundaries, tenant isolation, input validation, exports,
  and recovery from interrupted scans.
- Obtain human approval for any production provider or external-service
  integration and document its security-sensitive configuration.

**Exit criteria:** documented security review and explicit human approval for
each production integration; no automatic deployment or transaction signing.
