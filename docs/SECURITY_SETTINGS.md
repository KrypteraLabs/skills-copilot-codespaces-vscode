# GitHub security settings checklist

These settings are recommendations for an authorized repository maintainer to
review and enable manually. This repository does not change account or
organization settings, activate paid services, or change branch protection.

## Repository access and Actions

- [ ] Keep repository visibility and collaborator access limited to authorized
  maintainers.
- [ ] Set the Actions workflow `GITHUB_TOKEN` default permission to read-only.
- [ ] Require approval for workflows from outside collaborators where supported.
- [ ] Restrict which actions are allowed to those required by the repository.
- [ ] Do not make secrets available to workflows running untrusted fork pull
  requests.
- [ ] Review workflow permissions and pinned action SHAs when Dependabot opens
  workflow update pull requests.

## Protect the default branch

- [ ] Require pull requests before merging into `main`.
- [ ] Require at least one approving review and dismiss stale approvals after
  new commits.
- [ ] Require conversation resolution and the `Unit tests and security checks`
  and `Analyze Python` status checks.
- [ ] Require code-owner review for sensitive paths if maintainers add a
  suitable CODEOWNERS file.
- [ ] Restrict force pushes and branch deletion; apply protections to
  administrators or document any explicit bypass.
- [ ] Consider requiring signed commits if it fits the team's workflow.

## Secret scanning and vulnerability alerts

- [ ] Enable GitHub secret scanning and push protection where available for the
  repository plan and visibility.
- [ ] Enable Dependabot alerts and security update pull requests.
- [ ] Review CodeQL alerts and dependency audit findings before merge.
- [ ] If a feature is unavailable without a paid plan, leave it disabled and
  use the repository's existing review process; do not enable paid services
  without explicit approval.

## Pull request security reviews

- [ ] Require human review for monitoring, detection, secrets/configuration,
  CI workflow, and permission changes.
- [ ] Ensure review checks include mocked tests, static security analysis,
  dependency auditing, and CodeQL.
- [ ] Keep third-party Actions pinned to verified full-length commit SHAs.
- [ ] Never approve a security exception without documenting scope, evidence,
  owner, and expiry.
