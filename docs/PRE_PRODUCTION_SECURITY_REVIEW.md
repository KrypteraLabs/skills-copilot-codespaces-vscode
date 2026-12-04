# Pre-production security review

## Review status and limits

**Status: NOT PRODUCTION READY.** This is a static defensive review of the
repository configuration and prototype source. It did not install dependencies,
run pytest/CodeQL/Bandit/pip-audit, contact an RPC, configure a live AI or
payment provider, or deploy a service. Python runtime dependencies and pytest
are not installed in the current environment. No GitHub settings were changed.

The local review found no active credential value in the changed files. Exact
direct dependency versions were checked against GitHub's advisory database;
no advisories were returned for the reviewed versions. This does not certify
transitive dependencies, lockfiles, runtime configuration, or future releases.
See [open issues](OPEN_ISSUES.md).

## Control-by-control assessment

| Area | Current control / observation | Status |
| --- | --- | --- |
| Authentication | The FastAPI surface only exposes an offline health endpoint. No user login, API key, OAuth, or service authentication exists. | **Unresolved; do not expose beyond loopback.** |
| Authorization | No tenant-facing API or resource authorization is implemented. In-memory subscription records are not an authorization boundary. | **Unresolved; required before multi-user use.** |
| Dependency vulnerabilities | Direct packages are version-pinned; Dependabot and a `pip-audit` CI step are configured. The frontend has no npm lockfile because install/lock generation was not approved. | **Partially configured; runtime audit not run.** |
| Secret exposure | `.gitignore` excludes environment files, private-key-like files, databases, logs, and build artifacts; `.env.example` contains blank RPC settings. Structured logs omit RPC URLs and wallet addresses. | **Configured; GitHub secret scanning/push protection must be enabled manually.** |
| API security | FastAPI docs/OpenAPI routes are disabled and `TrustedHostMiddleware` allows only localhost, loopback, and the test host. There are no business API routes. | **Health-only; no production API.** |
| Blockchain data integrity | Chain IDs are checked at provider construction; configured wallet/contract addresses are validated; event IDs deduplicate by network/block hash/transaction/log index; parent/block hashes detect shallow reorganizations. `scan_latest` applies a configurable confirmation depth. An explicitly opened SQLite store can persist canonical hashes and alerts. | **Prototype only; persistence is opt-in and RPC responses remain untrusted.** |
| Prompt injection | External finding strings are screened for common instruction-like patterns; AI is disabled by default and has no built-in provider or action/tool interface. | **Defense-in-depth only; pattern matching cannot prove all injection is absent.** |
| Sensitive-data redaction | Provider payload handling redacts sensitive-named fields, common token forms, private-key-sized hex strings, and wallet addresses. | **Best-effort; do not pass secrets or recovery phrases to analysis.** |
| Input validation | RPC scheme, chain, address, transaction-hash, score, threshold, and selected configuration values are validated. | **Partially covered by tests; broader fuzz/property tests remain.** |
| Logging and privacy | JSON records include operation/network/block metadata and intentionally omit addresses and endpoint strings. No raw event payloads are logged. | **Good prototype default; retention and access controls are not implemented.** |
| Rate limiting | Monitoring has a per-engine request limiter and exponential retry; subscription service has process-local per-minute and monthly usage caps. | **Not distributed; not an API gateway or DoS defense.** |
| Error handling | RPC calls retry and re-raise after the configured limit; HTTP health responses reveal only mock status. | **Review broad RPC exception retry behavior before production.** |
| Automated tests | Mock-based tests cover configuration, chain ID, retries, alerts, reorganizations, detection, prompt screening, and subscription limits. | **Not run in this environment; CI is configured but has not run.** |
| Deployment configuration | No container, hosting, RPC, AI-provider, billing, or production secrets configuration is present. Dashboard reads only local static mock data. | **No deployment target or production config.** |
| Human security review | PR template requests security review and workflows use read-only/default minimal token permissions with full action SHA pins. | **GitHub branch protections and secret scanning still need manual setup.** |

## Defensive conclusions

- The prototype has no transaction-signing, private-key, transfer, trading,
  approval-revocation, or automatic account-change code path.
- `MonitorEngine.from_configured_rpc()` deliberately initiates network access
  when explicitly called; imports and the API app do not connect to a chain.
- Findings distinguish observed events from events whose configured
  confirmation depth has been met, and separately classify suspected threats.
- Independent review identified a stale-branch alert return gap and sensitive
  field-name redaction gap. Both were fixed and regression tests added; tests
  still require an approved dependency setup to execute.
- Detection rules are heuristics. Scores and confidence are triage metadata,
  not calibrated probabilities or proof of compromise.
- Subscription/payment objects are in-memory demo behavior. No real payment
  gateway is present.

## Required follow-up

Resolve the security and operational items in
[OPEN_ISSUES.md](OPEN_ISSUES.md), complete [the Base Sepolia test plan](BASE_SEPOLIA_TEST_PLAN.md),
run approved dependency/test/security checks, and obtain human approval before
any external integration or deployment.
