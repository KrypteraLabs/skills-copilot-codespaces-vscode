# Kryptera Sentinel MVP architecture

## Purpose and scope

Kryptera Sentinel is a planned security monitoring product for blockchain
activity. The MVP focuses on evidence collection, explainable detection,
alerting, and incident reporting for **Base** and **Base Sepolia**. The design
does not deploy contracts, send transactions, sign messages, connect to a
wallet, or integrate with external services.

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
| `monitoring` | Read blocks, transactions, receipts, and logs; manage monitored targets and scan cursors for configured networks. | Sign, submit, or deploy transactions; access wallet secrets. |
| `risk_detection` | Run versioned deterministic checks for contract, approval, ownership, proxy, and suspicious-activity signals. | Treat heuristics as proof of exploitability or safety. |
| `reporting` | Build and export reports from stored alerts and evidence. | Execute embedded content or mutate chain state. |
| `api` | Validate requests, enforce application-level authorization boundaries, and expose monitoring, alert, report, and subscription endpoints. | Contain provider-specific polling or AI prompt logic. |
| `ai_analysis` | Convert selected evidence into an advisory analysis with provenance and uncertainty. | Make decisions, initiate actions, or replace rule-based evidence. |
| `storage` | Persist domain records and migrations using SQLite. | Store private keys, seed phrases, recovery phrases, or unnecessary secrets. |
| `common` | Shared configuration, domain types, and errors. | Create cross-module dependencies that bypass the defined interfaces. |

### Proposed request and event flow

1. Configuration selects Base or Base Sepolia and an allowlisted set of
   monitored addresses/contracts. No network is contacted merely by importing
   or starting the application.
2. The monitoring module uses an injected, read-only Web3 provider to fetch
   chain data and advances a persisted scan cursor only after data is stored.
3. Normalized records are passed to risk-detection rules. Each finding records
   rule identifier/version and evidence references.
4. Alerts are stored in SQLite. The API exposes validated, paginated queries;
   the reporting module exports selected records.
5. If explicitly enabled later, AI analysis receives a minimized evidence
   bundle and stores a separate advisory result. It cannot change alert
   evidence or execute actions.

## Network and data model

Initial supported network identifiers:

| Network | Chain ID | Intended use |
| --- | ---: | --- |
| Base | `8453` | Production-chain monitoring, read-only |
| Base Sepolia | `84532` | Test-network monitoring, read-only |

Provider endpoints are not embedded in source or documentation. Future
configuration must use operator-supplied settings, validate the connected chain
ID, and avoid logging credentials. No provider configuration or connection is
currently active.

The SQLite MVP should store only the data needed to operate:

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

The eventual FastAPI surface should be versioned and authenticated before
multi-user deployment. Example resource groups:

- `/api/v1/networks` and `/api/v1/monitored-targets`
- `/api/v1/transactions` and `/api/v1/alerts`
- `/api/v1/contracts/{address}/risk`
- `/api/v1/reports` and `/api/v1/reports/{id}/export`
- `/api/v1/subscriptions` and `/api/v1/entitlements`
- `/api/v1/analysis` for explicitly requested AI advisory analysis

These are design examples, not implemented endpoints. Enforce input validation,
pagination, tenant isolation, and authorization on every relevant operation.
Do not expose secret provider configuration. Exported reports should encode
untrusted chain strings safely and omit unnecessary personal data.

## Proposed repository structure

```text
.
├── .github/
│   └── copilot-instructions.md
├── docs/
│   ├── ARCHITECTURE.md
│   └── ROADMAP.md
├── src/
│   └── sentinel/
│       ├── __init__.py
│       ├── api/             # FastAPI routers, schemas, dependency wiring
│       ├── ai_analysis/     # Advisory analysis interface and provenance
│       ├── common/          # Configuration, domain types, shared errors
│       ├── monitoring/      # Read-only Web3.py clients and scan workflows
│       ├── reporting/       # Incident report generation and exports
│       ├── risk_detection/  # Versioned, explainable detection rules
│       └── storage/         # SQLite repositories and schema migrations
└── tests/
    ├── unit/
    └── integration/
```

The tree is a proposed structure, not an implemented application. Keep tests
for each module alongside this separation. Unit tests should use deterministic
fixtures and mocked provider interfaces; integration tests should use a local
SQLite database and must not require external network access.

## Security and operational boundaries

- Follow the repository's [development instructions](../.github/copilot-instructions.md).
- Keep provider access read-only and inject the provider into monitoring
  components; do not make a signer part of the application architecture.
- Treat chain data, contract metadata, and AI-generated text as untrusted input.
- Pin and review dependencies before adding them. Do not install dependencies
  or connect to a provider as part of this architecture-only stage.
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
