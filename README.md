# Kryptera Sentinel

Kryptera Sentinel is Kryptera Labs' planned blockchain security monitoring and
threat-analysis platform. This repository now contains an offline-first
monitoring/detection prototype, a mock-only Next.js dashboard, security
automation configuration, and operational readiness documentation.

> **Safety and status:** No service is deployed, no blockchain RPC is contacted
> unless a configured monitor is explicitly constructed, and no wallet, signing,
> transaction, payment, or external AI integration is enabled. The dashboard
> uses static mock data and is not connected to the Python API.

## Features in this prototype

- Read-only Web3.py monitoring for Base (`8453`) and Base Sepolia (`84532`).
- ERC-20 transfers/approvals, NFT operator approvals, configured contract
  ownership/proxy events, configurable large-native-transaction alerts, retry
  and request-rate controls, chain validation, deduplication, and shallow
  reorganization handling.
- Explainable rule-based findings for unlimited approvals, unexpected
  permissions, configured ownership/proxy deviations, transaction patterns,
  potential draining activity, and explicitly allowlisted threat-intelligence
  indicators.
- Risk scores (0–100), confidence, evidence, recommended defensive actions,
  and separate event/finality status and threat classification.
- Optional AI-assisted explanation with an offline fallback, prompt-injection
  rejection, evidence separation, and sensitive-value redaction. No provider is
  built in or called by default.
- In-memory subscription tier entitlements, usage tracking, and rate limits;
  payments are simulated only.
- An offline-only FastAPI health surface and responsive mock dashboard under
  `/web`.
- CodeQL, Dependabot, Bandit, `pip-audit`, mocked pytest tests, and least-
  privilege workflow configuration.

## Stack

- Python 3.10+, FastAPI, Web3.py, SQLite for explicitly enabled local monitor
  state, pytest.
- Next.js 16 / React / TypeScript for the mock dashboard.
- Base and Base Sepolia as initial network targets.

## Repository map

```text
.github/                  Workflows, Dependabot, PR review template
contracts/                Reviewed interface/fixture space; no deployment
docs/                     Architecture, tests, security, operations, readiness
scripts/                  Reserved local utilities; no external scripts
src/api/                  Offline health endpoint only; no production API
src/analysis/              Optional advisory analysis
src/detection/             Explainable defensive rules
src/monitoring/            Read-only Web3.py monitor
src/reporting/             Reserved incident reporting package
src/security/              Configuration and local subscriptions/usage
src/storage/               Explicitly enabled local SQLite monitor state
tests/                    Mock-only unit tests
web/                      Next.js mock dashboard
```

See [the architecture](docs/ARCHITECTURE.md), [open issues](docs/OPEN_ISSUES.md),
and [development roadmap](docs/ROADMAP.md).

## Local setup

Dependencies are pinned in `pyproject.toml` and `web/package.json`. They have
not been installed in this task. Install only after explicit maintainer
approval. The frontend lockfile is also intentionally absent because dependency
installation/lock generation was not approved.

When approved, use a Python virtual environment and the setup in
[CONTRIBUTING.md](CONTRIBUTING.md). `.env.example` is a reference template;
the application reads process environment variables and does not automatically
load `.env`. Configure only approved read-only RPC endpoints and public
addresses through an approved local mechanism, and never enter private keys,
seed phrases, or recovery phrases.

The monitor's `from_configured_rpc` method initiates RPC requests when called.
Importing the packages or creating the FastAPI app makes no network requests.
The dashboard uses local mock data only and makes no backend/API calls.

## Security and operations

- Read [SECURITY.md](SECURITY.md) and
  [the pre-production review](docs/PRE_PRODUCTION_SECURITY_REVIEW.md).
- Follow [the Base Sepolia test plan](docs/BASE_SEPOLIA_TEST_PLAN.md).
- Review [manual GitHub security settings](docs/SECURITY_SETTINGS.md).
- Use [deployment](docs/DEPLOYMENT.md), [rollback](docs/ROLLBACK.md), and
  [incident response](docs/INCIDENT_RESPONSE.md) procedures only after
  authorization.
- Check [production readiness](docs/PRODUCTION_READINESS.md); no deployment is
  currently approved or ready.

## Explicitly out of scope

Transaction signing/submission, transfers, automated trading, private key or
recovery-phrase handling, automatic approval revocation, autonomous AI
actions, payment processing, wallet connection, and production deployment.
