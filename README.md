# Kryptera Sentinel

Kryptera Sentinel is a planned, AI-assisted blockchain security monitoring and
threat detection platform developed by Kryptera Labs. Its minimum viable
product (MVP) is designed to monitor Base and Base Sepolia, identify potentially
risky activity, and produce evidence-based security alerts and incident reports.

> **Current status:** This repository contains the product architecture and
> development plan only. No application, blockchain connection, external
> integration, or deployment is configured.

## MVP capabilities

- Monitor transactions and selected contract events.
- Analyze contract risks using explainable, rule-based checks.
- Track wallet token approvals and permission-related activity.
- Detect suspicious transactions, contract ownership changes, and proxy
  implementation upgrades.
- Generate alerts and exportable incident reports.
- Provide optional AI-assisted analysis of collected evidence. AI output is
  advisory and requires human review.
- Model subscription plans and feature entitlements without processing
  payments in the MVP.

## Technology choices

- **Python** for the application.
- **FastAPI** for the HTTP API.
- **Web3.py** behind a read-only blockchain access boundary.
- **SQLite** for local MVP persistence.
- **pytest** for automated tests.

The initial network targets are Base (chain ID `8453`) and Base Sepolia (chain
ID `84532`). Network access is not enabled by this documentation-only
repository state.

## Architecture and repository layout

See [the architecture document](docs/ARCHITECTURE.md) for component boundaries,
data flows, security controls, and the proposed source tree. The planned
application is divided into independent blockchain monitoring, risk detection,
reporting, API, and AI analysis modules.

## Development roadmap

See [the development roadmap](docs/ROADMAP.md) for phased milestones and
acceptance criteria.

## Security

Repository-wide development requirements are in
[`.github/copilot-instructions.md`](.github/copilot-instructions.md). In
particular, Sentinel is read-only by default: it must not sign transactions,
deploy contracts, request recovery phrases, or perform destructive actions
without human approval. AI analysis must never initiate an on-chain or account
action.

## Development environments

The planned development workflow supports Linux and Android Termux. Environment
setup and dependency installation are intentionally not included at this
architecture stage.
