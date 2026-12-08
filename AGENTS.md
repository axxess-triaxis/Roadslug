# AGENTS.md

Guidance for AI coding agents (Claude Code, Codex, Copilot, Cursor and others) working in this repository.

## Purpose

Roadslug reads a developer's public GitHub repositories, maps the evidence to skills, compares it with a target role and proposes build-to-proof projects. Every claimed skill links to a file, workflow or manifest line pinned to a commit; inferences are labelled.

## Repository map

- `src/roadslug/`: CLI, analysis, detection, GitHub client
- `roles/`: target role definitions
- `examples/`: example outputs
- `tests/`: pytest with `fakegh.py` (fake GitHub) and `fixtures/`

## Commands

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run roadslug analyze octocat --role roles/backend-engineer.yml --fixtures tests/fixtures/github/octocat --out reports/   # offline CLI smoke test
```

## CI

`ci.yml` runs all six commands above on pull requests and on pushes to `main`.

## Rules

- Every skill claim must cite evidence pinned to a commit; anything inferred is labelled *inferred* with a reason.
- Tests use the fake GitHub in `tests/fakegh.py`; never call the live API from tests.
- Keep ruff, ruff format and mypy clean; CI fails otherwise.
- Never commit secrets, tokens or `.env` files; document new variables by name only.
- Keep changes small and focused; match the style of the surrounding code.

## Further reading

- `README.md`
