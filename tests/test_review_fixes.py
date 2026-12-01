"""Regression tests for review findings on PR #1."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from roadslug.detect import parse_manifest
from roadslug.github import FixtureTransport, GitHubClient, GitHubError, HttpTransport
from roadslug.models import RepoSnapshot
from roadslug.roles import RoleError, load_role
from roadslug.scan import scan_user


def test_package_json_line_points_at_declaration_not_scripts() -> None:
    text = (
        "{\n"
        '  "description": "A next app tested with jest",\n'
        '  "scripts": {\n'
        '    "dev": "next dev",\n'
        '    "test": "jest"\n'
        "  },\n"
        '  "dependencies": {\n'
        '    "next": "14.0.0"\n'
        "  },\n"
        '  "devDependencies": {\n'
        '    "jest": "29.0.0"\n'
        "  }\n"
        "}\n"
    )
    lines = {d.name: d.line for d in parse_manifest("package.json", text)}
    assert lines == {"next": 8, "jest": 11}


def test_pyproject_line_points_at_declaration_not_description() -> None:
    text = (
        "[project]\n"
        'name = "svc"\n'
        'description = "Built with FastAPI and pytest"\n'
        "dependencies = [\n"
        '  "fastapi>=0.110",\n'
        "]\n"
        "[dependency-groups]\n"
        'dev = ["pytest"]\n'
    )
    lines = {d.name: d.line for d in parse_manifest("pyproject.toml", text)}
    assert lines == {"fastapi": 5, "pytest": 8}


def test_evidence_urls_percent_encode_paths() -> None:
    snap = RepoSnapshot(owner="u", name="r", html_url="https://github.com/u/r", commit="a" * 40)
    url = snap.blob_url("docs/notes (old).md", 3)
    assert url == f"https://github.com/u/r/blob/{'a' * 40}/docs/notes%20%28old%29.md#L3"


@pytest.mark.parametrize("body", ["  - any_of: []\n", '  - skill: ""\n'])
def test_empty_requirement_is_rejected(tmp_path: Path, body: str) -> None:
    p = tmp_path / "role.yml"
    p.write_text("name: X\nrequired:\n" + body, encoding="utf-8")
    with pytest.raises(RoleError):
        load_role(p)


def test_one_failing_repo_is_skipped_not_fatal(fixture_dev: Path) -> None:
    # Remove one recorded response, so that repo's API call fails.
    victims = list(fixture_dev.glob("repos_fixture_dev_web_app_languages__*.json"))
    assert len(victims) == 1
    victims[0].unlink()
    result = scan_user(GitHubClient(FixtureTransport(fixture_dev)), "fixture-dev")
    assert [s.name for s in result.snapshots] == ["api-service"]
    skipped = {s.name: s.skipped for s in result.summaries if s.skipped}
    assert "web-app" in skipped
    assert skipped["web-app"] is not None
    assert "no recorded fixture" in skipped["web-app"]


def test_network_errors_become_github_errors() -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    transport = HttpTransport(transport=httpx.MockTransport(boom))
    with pytest.raises(GitHubError, match="connection refused"):
        transport.get("/users/x/repos", {})
