# Deployment instructions

## Current status

**There is no approved deployment target and no production deployment
configuration.** This document is a guarded future procedure, not authorization
to deploy. The dashboard is mock-only, the Python API exposes only `/healthz`,
there is no persistent database, and no authentication or production API is
implemented.

## Preconditions for any future deployment

- Obtain explicit written approval for the target environment, external
  connections, and dependency installation.
- Resolve all **blocking** items in [OPEN_ISSUES.md](OPEN_ISSUES.md).
- Complete and record the [production readiness checklist](PRODUCTION_READINESS.md).
- Review latest dependency lockfiles and security scan results.
- Use a supported host with TLS termination, private network boundaries,
  restricted outbound egress, and a documented secret manager.
- Provision a read-only Base Sepolia RPC first. Base mainnet remains disabled
  until separately approved.
- Ensure no signing key, wallet seed, recovery phrase, payment credential, or
  unrelated API token is available to the monitoring service.
- Configure application authentication/authorization before exposing business
  APIs; today there are no business API routes.
- Keep AI analysis disabled unless a provider and data-handling path are
  approved. Any provider must be text-only and action/tool-free.
- Do not enable billing, payment processing, or paid infrastructure without
  separate approval.

## Approved local preview only

After dependency installation is explicitly approved:

1. Copy `.env.example` to an ignored local `.env`.
2. Keep RPC URLs unset for the dashboard-only preview.
3. Generate and review the frontend lockfile before installing web packages.
4. Run the frontend locally on loopback; do not use a public network bind.
5. Confirm the preview banner remains visible and all shown values remain mock
   data.
6. Do not configure production secrets or publish the preview.

Python dependency setup and CI commands are documented in
[CONTRIBUTING.md](../CONTRIBUTING.md). An ASGI server, database, authentication
provider, production RPC, and hosting platform are intentionally not selected.

## Configuration safeguards

- Do not put credentials in the RPC URL user-info section; the monitor rejects
  those URLs. Never log endpoint strings.
- Do not accept RPC URLs or monitored addresses from unauthenticated API
  requests.
- Use only explicit allowlists of monitored addresses and contracts.
- Keep `AI_ANALYSIS_ENABLED=false` and all payment behavior simulated.
- Set a conservative confirmation depth and rate limit based on approved
  provider constraints.
- Restrict the dashboard CSP and review Next.js framework requirements before
  any production release; the current CSP permits inline scripts for the
  prototype and is not production hardened.

## Deployment record

No deployment has been run or approved. If later approved, record operator,
approval reference, artifact digest, dependency lock digest, environment,
configuration version (excluding secrets), checks, deployment time, and
rollback owner in the release record.
