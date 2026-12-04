## Summary

Describe the change and its user-visible impact.

## Validation

- [ ] Focused tests added or updated
- [ ] Unit tests pass with mocked responses and no external network dependency
- [ ] Bandit and dependency audit pass

## Security review

- [ ] No credentials, private keys, recovery phrases, databases, or sensitive logs are included
- [ ] Blockchain access remains read-only; no signing, transfers, or trading were added
- [ ] Inputs, untrusted chain data, and exported output are handled safely
- [ ] Workflow permissions and third-party action SHA pins were reviewed
- [ ] Human security review requested for security-sensitive changes

## Risk and rollback

Describe any security impact, limitations, and rollback considerations.
