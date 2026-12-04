# Kryptera Sentinel development roadmap

This roadmap sequences the MVP while preserving the read-only, human-reviewed
security boundaries. No phase authorizes automatic deployment, transaction
signing, or connection to an external AI, payment, or identity service.

## Phase 0 — Architecture and guardrails

- [x] Define the MVP scope, module boundaries, proposed repository structure,
  security rules, and initial networks.
- [x] Add security guardrails, pinned dependency declarations, and CI templates.

**Exit criteria:** architecture and development constraints are reviewed by a
human.

## Phase 1 — Local application foundation

- [x] Create the Python module structure, pinned top-level dependency
  declarations, minimal offline FastAPI health surface, and mock unit tests.
- [x] Add an optional local SQLite store for monitored block hashes and alerts.
- [ ] Add migrations and persistent repositories for subscriptions, usage, and
  reports.
- [ ] Verify approved setup and tests on Linux and Android Termux.

**Exit criteria:** application starts locally without connecting to a chain or
external service; tests use local fixtures only.

## Phase 2 — Read-only Base monitoring

- [x] Implement injectable Web3.py read-only providers, chain ID checks, event
  polling, retry/rate limiting, threshold alerts, and in-memory reorg/dedup
  handling.
- [x] Add mocked provider tests for mainnet config, retries, thresholds, and
  replacement events.
- [ ] Add durable cursor/event persistence and Base Sepolia RPC integration
  tests after approval.

**Exit criteria:** monitoring never signs or submits transactions; chain access
is explicit, configurable, and disabled by default.

## Phase 3 — Explainable risk detection

- [x] Add rules for unlimited approvals, configured unexpected permissions,
  ownership/proxy deviations, transaction frequency/draining patterns, and
  approved threat-intelligence indicators.
- [x] Include evidence, 0–100 scores, confidence, recommendations, and
  suspected-vs-event classification.
- [ ] Add rule versioning, broader contract checks, persistent findings, and
  validated production threat-intelligence governance.

**Exit criteria:** each supported signal is covered by offline tests and
findings distinguish detected evidence from inferred risk.

## Phase 4 — API, reporting, and subscription entitlements

- [x] Add in-memory configurable tier entitlements, API usage counters/rate
  limits, and simulated-only payment receipts.
- [x] Add mock-only report CSV export in the browser with spreadsheet formula
  neutralization.
- [ ] Implement authenticated, tenant-isolated API endpoints and persistent
  usage/report data.

**Exit criteria:** API tests use local storage; report exports omit secrets and
handle untrusted chain text safely.

## Phase 5 — AI-assisted analysis

- [x] Define optional text-only provider interface, deterministic fallback,
  evidence separation, prompt-injection screening, and redaction.
- [ ] Integrate a reviewed provider only after explicit approval and security
  evaluation; keep tool access disabled.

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

## Phase 7 — Dashboard and operations preparation

- [x] Add a responsive Next.js/TypeScript mock dashboard with no backend
  connection or external font/service requests.
- [x] Document pre-production review, Base Sepolia test plan, deployment,
  rollback, incident-response, readiness, and unresolved items.
- [ ] Complete dependency lock/audit, approved integration testing, production
  control implementation, and human release approval.
