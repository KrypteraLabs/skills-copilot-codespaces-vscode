# Security policy

## Supported scope

Kryptera Sentinel is currently an early-stage, read-only monitoring project.
Security reports should identify the affected file or component, impact,
reproduction evidence, and a suggested mitigation. Do not include real wallet
recovery phrases, private keys, access tokens, or provider credentials in an
issue or report.

## Security boundaries

- The monitoring engine only reads public chain data. It does not expose
  transaction signing, submission, transfers, or trading functionality.
- Monitor only public addresses you are authorized to observe. Treat public
  address lists as potentially sensitive operational data.
- Configure RPC URLs through local environment variables. Do not commit actual
  endpoint credentials or provider tokens.
- Treat chain logs and model-derived content as untrusted input.
- Findings are signals for human investigation, not proof that a contract or
  wallet is compromised.
- No production deployment, external integration, or automated remediation is
  configured by this repository.

## Reporting

Use the repository's private vulnerability reporting channel if one is enabled
for this repository. Otherwise, contact the maintainers privately before
publishing details. Do not test against third-party wallets or contracts
without authorization.

## Maintainer checklist

- Review dependency and CodeQL results before merging.
- Require human review for security-sensitive changes.
- Keep GitHub Actions permissions to the minimum required by each workflow.
- Do not dismiss a security alert without documenting the rationale.
- Never store secrets, private keys, or recovery phrases in issues, logs, or
  source control.
