# Development instructions

These rules apply to all development in this repository:

- Follow secure-by-design and least-privilege principles.
- Never hardcode passwords, private keys, API keys, or seed phrases. Use
  environment configuration or an approved secret store for future
  integrations.
- Never request, collect, store, or access wallet recovery phrases.
- Never execute unapproved external scripts.
- Never automatically deploy smart contracts or automatically sign blockchain
  transactions.
- Never automatically create API tokens or OAuth integrations.
- Never modify GitHub account or organization permissions.
- Never push changes without explicit authorization.
- Use read-only blockchain connections by default. Do not add signing,
  transaction submission, or wallet-key access to monitoring components.
- Pin dependencies and review them for security and license suitability before
  adding them.
- Document all security-sensitive changes, including their risks and controls.
- Require human approval before destructive operations.
- Keep development workflows usable on both Android Termux and Linux.

For AI-assisted analysis, treat model output as untrusted advisory content:
ground findings in collected evidence, preserve uncertainty, and require human
review before any consequential action.
