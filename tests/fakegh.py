"""Build a synthetic GitHub user ("fixture-dev") in the recorded-fixture format.

The octocat fixtures are a real recording but contain no code, manifests or
workflows. This synthetic user covers the rest of the pipeline: pagination,
manifests, tests, CI, inferred skills and skipped repos.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

from roadslug.github import fixture_filename, request_key

USER = "fixture-dev"

PYPROJECT = """\
[project]
name = "api-service"
dependencies = [
    "fastapi>=0.110",
    "sqlalchemy>=2.0",
]

[dependency-groups]
dev = ["pytest>=8", "mypy>=1.10"]

[tool.mypy]
strict = true
"""

PACKAGE_JSON = json.dumps(
    {
        "name": "web-app",
        "dependencies": {"react": "^18.3.0", "express": "^4.19.0"},
        "devDependencies": {"typescript": "^5.5.0", "vitest": "^2.0.0"},
    },
    indent=2,
)

REPOS: dict[str, dict[str, Any]] = {
    "api-service": {
        "sha": "a" * 40,
        "languages": {"Python": 5200, "Dockerfile": 300},
        "files": {
            "README.md": 1800,
            "LICENSE": 1070,
            "pyproject.toml": len(PYPROJECT),
            "Dockerfile": 300,
            ".github/workflows/ci.yml": 640,
            "src/api_service/__init__.py": 0,
            "src/api_service/main.py": 2400,
            "tests/test_main.py": 900,
            "tests/test_models.py": 700,
            "node_modules/leftpad/index.js": 50,
        },
        "manifests": {"pyproject.toml": PYPROJECT},
    },
    "web-app": {
        "sha": "b" * 40,
        "languages": {"TypeScript": 8000, "Shell": 120},
        "files": {
            "README.md": 120,
            "package.json": len(PACKAGE_JSON),
            "tsconfig.json": 300,
            "src/App.tsx": 1500,
            "src/server.ts": 900,
        },
        "manifests": {"package.json": PACKAGE_JSON},
    },
}


def _write(
    root: Path, path: str, params: dict[str, str], body: Any, status: int = 200, **headers: str
) -> None:
    key = request_key(path, params)
    payload = {"request": key, "status": status, "headers": headers, "body": body}
    (root / fixture_filename(key)).write_text(json.dumps(payload), encoding="utf-8")


def _repo_meta(name: str, **extra: Any) -> dict[str, Any]:
    return {
        "name": name,
        "full_name": f"{USER}/{name}",
        "html_url": f"https://github.com/{USER}/{name}",
        "owner": {"login": USER},
        "fork": False,
        "size": 100,
        "default_branch": "main",
        **extra,
    }


def build_fixture_dev(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    listing = [_repo_meta(n) for n in REPOS]
    listing += [_repo_meta("forked-lib", fork=True), _repo_meta("empty-repo", size=0)]
    base = f"/users/{USER}/repos"
    p1 = {"type": "owner", "per_page": "100", "page": "1"}
    p2 = {**p1, "page": "2"}
    link = f'<https://api.github.com{base}?type=owner&per_page=100&page=2>; rel="next"'
    _write(root, base, p1, listing[:2], link=link)
    _write(root, base, p2, listing[2:])

    # An empty repository has no branch yet: GitHub answers 404.
    _write(
        root, f"/repos/{USER}/empty-repo/branches/main", {}, {"message": "Branch not found"}, 404
    )
    # ...and its commit list answers 409 "Git Repository is empty".
    _write(
        root,
        f"/repos/{USER}/empty-repo/commits",
        {"per_page": "1"},
        {"message": "Git Repository is empty."},
        409,
    )

    for name, repo in REPOS.items():
        rp = f"/repos/{USER}/{name}"
        _write(root, f"{rp}/branches/main", {}, {"commit": {"sha": repo["sha"]}})
        tree = [{"path": p, "type": "blob", "size": s} for p, s in repo["files"].items()]
        _write(
            root,
            f"{rp}/git/trees/{repo['sha']}",
            {"recursive": "1"},
            {"sha": repo["sha"], "tree": tree, "truncated": False},
        )
        _write(root, f"{rp}/languages", {}, repo["languages"])
        for mpath, text in repo["manifests"].items():
            content = base64.b64encode(text.encode()).decode()
            _write(
                root,
                f"{rp}/contents/{mpath}",
                {"ref": repo["sha"]},
                {"encoding": "base64", "content": content},
            )
    return root


def write_response(
    root: Path, path: str, params: dict[str, str], body: Any, status: int = 200
) -> None:
    """Add or replace one recorded response (for tests that tweak the fixture)."""
    _write(root, path, params, body, status)
