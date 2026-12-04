# Kryptera Sentinel MVP architecture

## Purpose and scope

Kryptera Sentinel is a security monitoring prototype for blockchain activity.
It focuses on evidence collection, explainable detection, alerting, and
incident analysis for **Base** and **Base Sepolia**. The source includes a
read-only monitor, deterministic risk rules, optional advisory analysis,
in-memory subscription entitlements, an offline FastAPI health endpoint, and a
static mock dashboard. It does not deploy contracts, send transactions, sign
messages, connect to a wallet, process payments, or call an external AI service.

## Design principles

- **Read-only by default:** monitoring code may read chain data but must have
  no transaction-signing or transaction-submission capability.
- **Least privilege and separation of concerns:** each module receives only
  the data and interfaces it needs.
- **Evidence before conclusions:** findings link to chain, block, transaction,
  contract, and rule/model provenance where available.
- **Human accountable:** AI output and high-impact findings are advisory;
  humans review consequential decisions.
- **Portable MVP:** Python modules and SQLite should be usable on Linux and
  Android Termux. Platform-specific setup must be documented when implementation
  begins.

## MVP capabilities

1. **Blockchain transaction monitoring** — track configured addresses and
   contracts using block and log data; maintain a resumable scan cursor.
2. **Smart contract risk analysis** — apply deterministic checks to available
   contract metadata and bytecode, reporting evidence and limitations rather
   than asserting that a contract is safe.
3. **Wallet permission and token approval monitoring** — identify supported
   approval and permission events and, where supported, query current allowance
   state without controlling the wallet.
4. **Suspicious transaction detection** — evaluate transaction and event
   features against versioned detection rules and produce severity, rationale,
   and evidence references.
5. **Ownership-change detection** — monitor recognized ownership and role
   administration events; detection coverage depends on available ABI/event
   information.
6. **Proxy upgrade monitoring** — monitor recognized upgrade events and
   implementation-address changes, including read-only inspection of the
   standardized EIP-1967 implementation slot where applicable.
7. **Security alerts** — persist findings with status, severity, timestamps,
   scope, and evidence references.
8. **Incident reports** — export filtered alert and evidence summaries in
   machine-readable JSON and CSV formats.
9. **AI-assisted analysis** — optionally summarize and correlate already
   collected evidence. Preserve source evidence, model/configuration metadata,
   uncertainty, and human-review status. AI must not trigger blockchain or
   account actions.
10. **Subscription-based services** — model organizations, plans, and feature
    entitlements. MVP subscription state is administrative/demo data only; no
    payment processor, billing API, or external identity integration is in
    scope.

## Component boundaries

The modules communicate through small Python interfaces and persisted domain
records. The API does not directly implement chain polling or detection logic.

| Module | Responsibility | Must not do |
| --- | --- | --- |
| `src/monitoring` | Read blocks and logs with Web3.py; validate chain IDs; identify tracked wallet/contract events; rate-limit/retry RPC calls; detect duplicate/reorganized observations in memory. | Sign, submit, or deploy transactions; access wallet secrets. |
| `src/detection` | Run deterministic rules for approvals, permissions, ownership, proxy changes, transaction patterns, and explicitly approved local threat-intelligence indicators. | Treat heuristics as proof of exploitability or safety. |
| `src/analysis` | Provide offline advisory explanations and an optional text-only provider interface with evidence separation, pattern screening, and redaction. | Execute instructions, use tools, initiate actions, or replace evidence. |
| `src/reporting` | Reserved package for future persisted incident reports; current CSV export uses static dashboard mock data. | Execute embedded content or mutate chain state. |
| `src/api` | Expose a loopback-host-validated health endpoint only; docs/schema endpoints are disabled. | Serve business data or expose an unauthenticated production API. |
| `src/security` | Hold local subscription tiers, feature entitlements, simulated payment receipts, and in-memory usage/rate tracking. | Process payments, issue credentials, or act as tenant authorization. |
| `web` | Render a responsive Next.js dashboard from local mock data; export a mock CSV. | Connect to a backend, wallet, RPC, payment, or AI provider. |
| SQLite | Optional explicitly opened local store for canonical block hashes and monitoring alerts. Subscription usage and reports remain in memory. | Store private keys, seed phrases, recovery phrases, or unnecessary secrets. |

### Proposed request and event flow

1. Configuration selects Base or Base Sepolia and an allowlisted set of
   monitored addresses/contracts. No network is contacted merely by importing
   or starting the application.
2. `MonitorEngine.from_configured_rpc()` explicitly creates a Web3.py HTTP
   provider and validates `eth_chainId`. Imports, the health app, and the
   dashboard do not connect to a provider.
3. Block/log records are normalized into alerts; the monitor applies request
   rate limits, retries, deduplication, parent/block hash checks, and
   confirmation-depth labels. State is in memory by default; an explicit local
   `SQLiteStateStore` can persist block hashes and alerts.
4. `ThreatDetectionEngine` emits findings with event/evidence status,
   classification, score, confidence, and a defensive recommendation.
5. `AnalysisAgent` defaults to local output. An optional caller-supplied
   text-only provider receives sanitized evidence only when explicitly enabled;
   no provider or action tools are included.
6. The dashboard reads static fixtures only. Subscription state, API usage,
   alert quota, and simulated payment receipts are local process memory.

## Network and data model

Initial supported network identifiers:

| Network | Chain ID | Intended use |
| --- | ---: | --- |
| Base | `8453` | Production-chain monitoring, read-only |
| Base Sepolia | `84532` | Test-network monitoring, read-only |

Provider endpoints are not embedded in source or documentation. Operators may
provide `BASE_RPC_URL` and `BASE_SEPOLIA_RPC_URL`; constructing a configured
monitor initiates RPC requests. RPC URL user-info credentials are rejected and
structured logs omit endpoint/address values. No endpoint is configured by the
example environment file.

The eventual SQLite MVP should store only the data needed to operate:

- network and scan-cursor metadata;
- monitored targets and user/organization ownership;
- normalized block, transaction, receipt, and relevant log references;
- versioned detection findings and evidence references;
- alert status and review history;
- report metadata and AI advisory provenance;
- subscription plan and entitlement records.

Use chain identifiers and transaction hashes as stable references. Avoid
duplicating large chain payloads unless required; define retention and deletion
behavior before production use. Never persist wallet secrets or recovery
phrases.

## API outline

Only `/healthz` is implemented in FastAPI, and it reports static mock mode.
Business endpoints must be versioned, authenticated, and authorized before
multi-user deployment. Example future resource groups:

- `/api/v1/networks` and `/api/v1/monitored-targets`
- `/api/v1/transactions` and `/api/v1/alerts`
- `/api/v1/contracts/{address}/risk`
- `/api/v1/reports` and `/api/v1/reports/{id}/export`
- `/api/v1/subscriptions` and `/api/v1/entitlements`
- `/api/v1/analysis` for explicitly requested AI advisory analysis

These are not implemented endpoints. Enforce input validation,
pagination, tenant isolation, and authorization on every relevant operation.
Do not expose secret provider configuration. Exported reports should encode
untrusted chain strings safely and omit unnecessary personal data.

## Repository structure

```text
.
├── .github/
│   ├── copilot-instructions.md
│   ├── dependabot.yml
│   └── workflows/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── BASE_SEPOLIA_TEST_PLAN.md
│   ├── DEPLOYMENT.md
│   ├── INCIDENT_RESPONSE.md
│   ├── OPEN_ISSUES.md
│   ├── PRE_PRODUCTION_SECURITY_REVIEW.md
│   ├── PRODUCTION_READINESS.md
│   └── ROLLBACK.md
├── src/
│   ├── analysis/
│   ├── api/
│   ├── detection/
│   ├── monitoring/
│   ├── reporting/
│   ├── security/
│   └── storage/
├── tests/                   # Mocked unit tests
└── web/                     # Next.js mock-only dashboard
```

Tests use deterministic fixtures and mocked provider interfaces and must not
require external network access. Persistent subscription/report repositories, schema migration management, and
broader integration tests remain future work.

## Security and operational boundaries

- Follow the repository's [development instructions](../.github/copilot-instructions.md).
- Keep provider access read-only and inject the provider into monitoring
  components; do not make a signer part of the application architecture.
- Treat chain data, contract metadata, and AI-generated text as untrusted input.
- Pin and review dependencies before adding them. Dependencies are not
  installed in this task, and no provider is contacted by default.
- Document threat assumptions, rule limitations, and security-sensitive
  changes. Require human approval before destructive operations.
- Do not deploy, create tokens/OAuth integrations, change GitHub permissions,
  or push changes without explicit authorization.

## MVP acceptance criteria

- Base and Base Sepolia are represented explicitly and chain ID is validated
  before any future provider-backed scan.
- Detection findings include evidence references, severity, and a rule version.
- Ownership, approvals, and supported proxy upgrade signals have testable
  detection rules and documented coverage limitations.
- Alerts can be queried and exported as JSON and CSV.
- AI output is stored separately as advisory analysis and cannot invoke actions.
- Subscription entitlements can be evaluated without a payment integration.
- Tests run without external services and target both Linux and Android Termux
  compatibility where practical.
