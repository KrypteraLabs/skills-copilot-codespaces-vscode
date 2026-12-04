# Rollback procedure

This procedure is a future operational guide only. No service is deployed and
there is no persistent Sentinel database to restore today.

## Before rollout

- [ ] Identify the previous reviewed artifact and its immutable digest.
- [ ] Record the release/configuration version, dependency lock digest, and
  rollout owner.
- [ ] Confirm a database backup/restore method after persistent storage is
  implemented.
- [ ] Define whether scan cursors and alert state can be restored or safely
  rebuilt; current state is process-local and ephemeral.
- [ ] Define health and alert-delivery signals before any API service exists.

## Rollback triggers

Rollback or stop a rollout if chain ID validation fails, chain data integrity
checks disagree, unexpected RPC traffic occurs, alert volume is anomalous,
authorization is bypassed, secrets appear in logs, the dashboard serves
non-mock data unexpectedly, or a release introduces an unapproved action path.

## Procedure after approval

1. Stop or isolate the affected service; do not make chain/account changes.
2. Preserve relevant sanitized application and platform logs with access
   controls; do not copy credentials into incident tickets.
3. Route traffic back to the last reviewed artifact using the chosen platform's
   approved mechanism.
4. Restore the last known-good configuration from a reviewed version, not from
   untrusted user input. Keep RPC access disabled until the cause is understood.
5. Restore database state only after confirming schema compatibility and
   integrity. Never roll back by deleting evidence needed for investigation.
6. Verify health, expected version, chain identity, and read-only behavior.
7. Notify maintainers, document impact and evidence, and keep the affected
   change disabled pending review.

No platform-specific command is supplied because no hosting platform is
selected. A maintainer must approve and document its rollback mechanism before
deployment.
