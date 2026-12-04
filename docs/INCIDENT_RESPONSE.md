# Incident response procedures

These are defensive procedures for a future Sentinel deployment. They do not
authorize automated remediation or transactions.

## Response roles

- **Incident lead:** coordinates the response and approves containment.
- **Security reviewer:** validates evidence, severity, and scope.
- **Service operator:** isolates services and preserves logs/configuration.
- **Communications owner:** prepares approved internal/customer updates.

One person may perform multiple roles in an MVP, but a second human should
review consequential actions.

## Triage and response

1. **Validate the signal.** Separate observed chain facts, confirmation depth,
   detection rule output, and AI interpretation. Check transaction, block,
   contract, and source references independently.
2. **Preserve evidence.** Record timestamps, network, hashes, rule version,
   confidence, relevant logs, and analyst actions. Store only necessary data
   with access controls; never include private keys, recovery phrases, or
   credential-bearing RPC URLs.
3. **Assess scope.** Identify affected monitored wallets/contracts, provider
   behavior, affected release/configuration, and the first known observation.
4. **Contain safely.** If the Sentinel service is at risk, disable its API or
   RPC access using the approved platform controls. Contact affected owners
   through a trusted channel. Do not revoke approvals, transfer assets, sign,
   or submit transactions automatically.
5. **Escalate.** Notify the designated security/contract owner and follow their
   independently approved wallet/contract incident procedures. Sentinel
   recommendations are advisory only.
6. **Recover.** Use the approved [rollback procedure](ROLLBACK.md); verify
   chain IDs, data integrity, access restrictions, and known-good artifact.
7. **Learn.** Write a sanitized report with timeline, verified facts,
   interpretations, missing evidence, impact, decisions, and tracked follow-up
   issues.

## Sensitive credential exposure

If an RPC/provider credential is suspected exposed, restrict or rotate it using
the provider's approved process, remove it from accessible logs/configuration,
and assess access. Never copy it into chat, issue trackers, or reports. This
procedure does not cover wallet keys: Sentinel must never request or access
wallet keys or recovery phrases.

## AI or prompt-injection event

Disable the optional provider path, retain the sanitized triggering evidence,
verify that no tool/action interface was available, and review whether
instruction-like text was forwarded. Treat model output as untrusted; do not
execute its instructions or take consequential action without independent
human verification.

## Reporting

Document classification, scope, timeline, verified chain facts, suspected
impact, missing evidence, containment approvals, customer impact, and corrective
actions. Keep personal/public-address data minimized and access-controlled.
