## Summary

<!-- Briefly describe what this PR changes and why. -->

## Type of Change

- [ ] Bug fix
- [ ] New feature / enhancement
- [ ] Reliability / test / CI improvement
- [ ] Documentation update

## Verification

<!-- List the commands you ran (for example: `pytest -v`, `ruff check .`, manual UI/CLI checks). -->

- [ ] `python -m compileall -q core memory voice knowledge tests app.py main.py`
- [ ] `pytest -v`
- [ ] `ruff check .` (if installed)

## Checklist

- [ ] My changes follow the guidelines in `CONTRIBUTING.md`.
- [ ] I added or updated unit tests without calling live external APIs or modifying real `.env` / `memory/user_profile.json`.
- [ ] I updated relevant documentation (`README.md`, `docs/architecture.md`) if behavior or config changed.
- [ ] No secrets, API keys, or personal user data are included in the diff.
