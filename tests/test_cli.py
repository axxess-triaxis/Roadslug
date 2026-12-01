"""End-to-end CLI runs against recorded fixtures (no network)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from roadslug.cli import app
from tests.conftest import ROOT

runner = CliRunner()
EXAMPLE_TIME = "2026-12-01T00:00:00+00:00"


def run(*args: str) -> str:
    result = runner.invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def test_octocat_fixtures_offline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)
    out = run(
        "analyze",
        "octocat",
        "--role",
        "roles/fullstack-ts.yml",
        "--fixtures",
        "tests/fixtures/github/octocat",
        "--out",
        str(tmp_path),
    )
    assert "from 6 repos, 19 API requests" in out
    data = json.loads((tmp_path / "octocat--fullstack-ts.json").read_text(encoding="utf-8"))
    status = {r["id"]: r["status"] for r in data["requirements"]}
    assert status["html"] == "has"
    assert status["css"] == "has"
    assert status["typescript"] == "missing"
    skipped = {r["name"]: r["skipped"] for r in data["repos"] if r["skipped"]}
    assert set(skipped) == {"boysenberry-repo-1", "linguist"}
    for req in data["requirements"]:
        for e in req["evidence"]:
            assert e["url"].startswith("https://github.com/octocat/")
            assert e["inferred"] == (e["reason"] is not None)


@pytest.mark.parametrize("ext", ["md", "json"])
def test_committed_example_is_current(
    ext: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """examples/ must match what the CLI produces from the fixtures today."""
    monkeypatch.chdir(ROOT)
    run(
        "analyze",
        "octocat",
        "--role",
        "roles/fullstack-ts.yml",
        "--fixtures",
        "tests/fixtures/github/octocat",
        "--out",
        str(tmp_path),
        "--generated-at",
        EXAMPLE_TIME,
    )
    name = f"octocat--fullstack-ts.{ext}"
    expected = (ROOT / "examples" / name).read_text(encoding="utf-8")
    assert (tmp_path / name).read_text(encoding="utf-8") == expected


def test_synthetic_user_covers_inferred_and_pagination(fixture_dev: Path, tmp_path: Path) -> None:
    out = run(
        "analyze",
        "fixture-dev",
        "--role",
        str(ROOT / "roles" / "backend-engineer.yml"),
        "--fixtures",
        str(fixture_dev),
        "--out",
        str(tmp_path),
    )
    assert "from 2 repos" in out
    data = json.loads((tmp_path / "fixture-dev--backend-engineer.json").read_text("utf-8"))
    reqs = {r["id"]: r for r in data["requirements"]}
    assert reqs["testing"]["status"] == "has"
    assert reqs["ci"]["status"] == "has"
    assert reqs["ci"]["evidence"][0]["kind"] == "workflow"
    assert reqs["containers"]["status"] == "has"
    assert reqs["rest-api"]["status"] == "inferred"
    assert reqs["sql-databases"]["status"] == "inferred"
    assert reqs["terraform"]["status"] == "missing"
    lang = reqs["any:python|go|java|csharp|rust|typescript"]
    assert lang["status"] == "has"
    assert set(lang["matched_skills"]) == {"python", "typescript"}
    fw = reqs["any:fastapi|django|flask|express|nestjs|gin|aspnet-core|axum"]
    assert fw["status"] == "has"
    assert fw["evidence"][0]["url"].endswith("/pyproject.toml#L4")
    for r in data["requirements"]:
        n = len(r["projects"])
        assert (n == 0) if r["status"] == "has" else (3 <= n <= 5)
    skipped = {r["name"]: r["skipped"] for r in data["repos"] if r["skipped"]}
    assert skipped["forked-lib"].startswith("fork")
    assert skipped["empty-repo"] == "empty repository"
    md = (tmp_path / "fixture-dev--backend-engineer.md").read_text("utf-8")
    assert "## Inferred (2)" in md
    assert "*inferred:" in md
    assert "- [ ] " in md


def test_max_repos(fixture_dev: Path, tmp_path: Path) -> None:
    out = run(
        "analyze",
        "fixture-dev",
        "--role",
        str(ROOT / "roles" / "backend-engineer.yml"),
        "--fixtures",
        str(fixture_dev),
        "--out",
        str(tmp_path),
        "--max-repos",
        "1",
    )
    assert "from 1 repos" in out


def test_bad_role_exits_2(tmp_path: Path) -> None:
    result = runner.invoke(app, ["analyze", "x", "--role", str(tmp_path / "missing.yml")])
    assert result.exit_code == 2
    assert "role file not found" in result.output


def test_missing_fixture_exits_1(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "analyze",
            "ghost",
            "--role",
            str(ROOT / "roles" / "backend-engineer.yml"),
            "--fixtures",
            str(tmp_path),
            "--out",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 1
    assert "no recorded fixture" in result.output
