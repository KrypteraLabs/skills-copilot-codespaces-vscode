# Contributing

## Development principles

Read [the repository development instructions](.github/copilot-instructions.md)
and [security policy](SECURITY.md) before contributing. Changes should keep
blockchain access read-only, avoid secrets, and preserve support for Linux and
Android Termux.

## Local workflow

1. After maintainer approval, use Python 3.10 or newer and create an isolated
   virtual environment.
2. After dependency-installation approval, install the pinned project and
   development dependencies with
   `python -m pip install -e ".[dev]"`.
3. Use mocked chain responses in tests. Tests must not require network access or
   real RPC credentials.
4. Run `python -m pytest`, `python -m bandit -r src`, and `pip-audit` before
   opening a pull request.
5. Review the diff for secrets, generated files, and unrelated changes.

Do not install dependencies, connect to external services, or deploy services
unless the project owner approves. Do not run frontend dependency setup until a
reviewed lockfile is available.

## Pull requests

- Explain the problem, behavior change, and security impact.
- Include focused tests for new behavior and edge cases.
- Link relevant alerts or issues without including secrets.
- Request a human security review for changes to monitoring, configuration,
  permissions, or workflows.
- Never commit credentials, local databases, sensitive logs, or generated
  provider data.
