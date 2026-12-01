"""Regression tests for review findings on PR #1."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

import httpx
import pytest

from roadslug.analyze import build_report, evaluate
from roadslug.detect import detect, parse_manifest
from roadslug.github import (
    FixtureTransport,
    GitHubClient,
    GitHubError,
    HttpTransport,
    RateLimitError,
    Response,
)
from roadslug.models import Evidence, RepoFile, RepoSnapshot
from roadslug.roles import Requirement, Role, RoleError, load_role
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


# --- second review round --------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "[tool]\nx = 1\n",
        "tool = 1\n",
        '[project]\ndependencies = [{name = "x"}]\n',
        '[project.optional-dependencies]\ndocs = [1, "mkdocs"]\n',
        "[project]\ndependencies = 5\n",
    ],
)
def test_odd_pyproject_never_raises(text: str) -> None:
    snap = RepoSnapshot(
        owner="u",
        name="r",
        html_url="https://github.com/u/r",
        commit="a" * 40,
        files=[RepoFile(path="pyproject.toml", size=10)],
        manifests={"pyproject.toml": text},
    )
    detect(snap)  # must not raise


def test_pyproject_line_ignores_quoted_description_and_keywords() -> None:
    text = (
        "[project]\n"
        'name = "svc"\n'
        'description = "fastapi service"\n'
        'keywords = ["fastapi"]\n'
        'dependencies = ["fastapi>=0.110"]\n'
    )
    lines = {d.name: d.line for d in parse_manifest("pyproject.toml", text)}
    assert lines == {"fastapi": 5}


def test_line_anchor_ignores_description_in_json_and_cargo() -> None:
    text = '{"description": "uses react", "dependencies": {"react": "18"}}'
    (dep,) = parse_manifest("package.json", text)
    assert dep.line == 1
    cargo = '[package]\nname = "x"\ndescription = "axum app"\n[dependencies]\naxum = "0.7"\n'
    assert {d.name: d.line for d in parse_manifest("Cargo.toml", cargo)} == {"axum": 5}


def test_paths_with_hash_and_question_mark_are_encoded() -> None:
    snap = RepoSnapshot(owner="u", name="r", html_url="https://github.com/u/r", commit="a" * 40)
    assert snap.blob_url("src/demo#1?.py").endswith("/src/demo%231%3F.py")


def test_json_report_keeps_every_evidence_item() -> None:
    by_skill = {
        "python": [
            Evidence(
                skill="python",
                repo=f"r{i}",
                kind="file",
                url=f"https://github.com/u/r{i}/blob/x/a.py",
                detail="a.py",
            )
            for i in range(12)
        ]
    }
    r = evaluate(Requirement(skill="python"), "required", by_skill)
    assert r.evidence_total == 12
    assert len(r.evidence) == 12


def test_duplicate_yaml_keys_are_rejected(tmp_path: Path) -> None:
    p = tmp_path / "role.yml"
    p.write_text(
        "name: X\nrequired:\n  - skill: python\nrequired:\n  - skill: go\n", encoding="utf-8"
    )
    with pytest.raises(RoleError, match="duplicate key"):
        load_role(p)


@pytest.mark.parametrize("weight", [".inf", ".nan"])
def test_non_finite_weight_is_rejected(tmp_path: Path, weight: str) -> None:
    p = tmp_path / "role.yml"
    p.write_text(f"name: X\nrequired:\n  - skill: python\n    weight: {weight}\n", "utf-8")
    with pytest.raises(RoleError):
        load_role(p)


def test_size_zero_repo_with_content_is_still_scanned(fixture_dev: Path) -> None:
    (page1,) = fixture_dev.glob("users_fixture_dev_repos_page_1_*.json")
    data = json.loads(page1.read_text("utf-8"))
    for repo in data["body"]:
        if repo["name"] == "api-service":
            repo["size"] = 0  # GitHub recomputes size hourly; a fresh push can report 0
    page1.write_text(json.dumps(data), "utf-8")
    result = scan_user(GitHubClient(FixtureTransport(fixture_dev)), "fixture-dev")
    assert "api-service" in [s.name for s in result.snapshots]
    skipped = {s.name: s.skipped for s in result.summaries if s.skipped}
    assert skipped["empty-repo"] == "empty repository"


def _rate_limited_scan(fixture_dev: Path, glob: str) -> None:
    (victim,) = fixture_dev.glob(glob)
    data = json.loads(victim.read_text("utf-8"))
    data.update(
        status=403,
        headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "99999999999"},
        body={"message": "API rate limit exceeded"},
    )
    victim.write_text(json.dumps(data), "utf-8")
    client = GitHubClient(FixtureTransport(fixture_dev), max_wait_seconds=1)
    scan_user(client, "fixture-dev")


def test_rate_limit_during_repo_scan_stops_the_run(fixture_dev: Path) -> None:
    with pytest.raises(RateLimitError):
        _rate_limited_scan(fixture_dev, "repos_fixture_dev_web_app_languages__*.json")


def test_rate_limit_during_manifest_read_stops_the_run(fixture_dev: Path) -> None:
    with pytest.raises(RateLimitError):
        _rate_limited_scan(fixture_dev, "repos_fixture_dev_web_app_contents_*.json")


def test_no_wait_after_the_last_retry() -> None:
    slept: list[float] = []
    limited = Response(429, {"retry-after": "5"}, {})

    class Always:
        def get(self, path: str, params: Mapping[str, str]) -> Response:
            return limited

    client = GitHubClient(Always(), sleep=slept.append, max_retries=2)
    with pytest.raises(RateLimitError):
        client.languages("o", "r")
    assert slept == [5.0, 5.0]  # 3 attempts, 2 waits in between


def test_distinct_role_files_get_distinct_report_names(tmp_path: Path) -> None:
    from roadslug.report import write_reports

    report = build_report(
        user="u",
        role=Role(name="R", required=[Requirement(skill="python")]),
        role_file="r.yml",
        snapshots=[],
        summaries=[],
        notes=[],
        generated_at="t",
        source="s",
    )
    a, _ = write_reports(report, tmp_path, "backend_engineer")
    b, _ = write_reports(report, tmp_path, "backend-engineer")
    assert a != b


def test_empty_repos_do_not_use_up_max_repos_slots(fixture_dev: Path) -> None:
    # Alphabetical: api-service, empty-repo, (forked-lib), web-app.
    result = scan_user(GitHubClient(FixtureTransport(fixture_dev)), "fixture-dev", max_repos=2)
    assert [s.name for s in result.snapshots] == ["api-service", "web-app"]
    skipped = {s.name: s.skipped for s in result.summaries if s.skipped}
    assert skipped["empty-repo"] == "empty repository"


# --- third review round ---------------------------------------------------------------


def test_npm_optional_dependencies_are_read() -> None:
    text = '{"optionalDependencies": {"playwright": "1"}}'
    assert {d.name for d in parse_manifest("package.json", text)} == {"playwright"}


def test_cargo_target_specific_dependencies_are_read() -> None:
    text = '[package]\nname = "x"\n[target.\'cfg(unix)\'.dependencies]\naxum = "0.7"\n'
    assert {d.name: d.line for d in parse_manifest("Cargo.toml", text)} == {"axum": 4}


@pytest.mark.parametrize("value", ["Wed, 21 Oct 2015 07:28:00 GMT", "soon"])
def test_non_numeric_retry_after_still_gives_rate_limit_error(value: str) -> None:
    class Always:
        def get(self, path: str, params: Mapping[str, str]) -> Response:
            return Response(429, {"retry-after": value}, {})

    client = GitHubClient(Always(), max_wait_seconds=1, sleep=lambda _s: None)
    with pytest.raises(RateLimitError):
        client.languages("o", "r")


def test_backslash_in_path_cannot_break_out_of_link_label() -> None:
    from roadslug.report import _evidence_line

    e = Evidence(
        skill="python",
        repo="r",
        kind="file",
        url="https://github.com/u/r/blob/x/a.py",
        detail=r"1 Python file: a\](https://evil.example)\[.py",
    )
    line = _evidence_line(e)
    # The path's own backslash is escaped (\\), then the bracket (\]).
    expected = r"- [1 Python file: a\\\](https://evil.example)\\\[.py](https://github.com/u/r/"
    assert line.startswith(expected)


@pytest.mark.parametrize(
    "body",
    [
        "name: X\nrequired:\n  - skill: python\nnice-to-have:\n  - skill: go\n",
        "name: X\nrequired:\n  - skill: python\n    weigth: 3\n",
    ],
)
def test_unknown_role_fields_are_rejected(tmp_path: Path, body: str) -> None:
    p = tmp_path / "role.yml"
    p.write_text(body, encoding="utf-8")
    with pytest.raises(RoleError, match="Extra inputs"):
        load_role(p)


def test_size_zero_and_missing_branch_is_not_called_empty(fixture_dev: Path) -> None:
    # web-app: size 0 in the listing, and its default branch cannot be read,
    # but the repository has commits. That is "not readable", not "empty".
    (page1,) = fixture_dev.glob("users_fixture_dev_repos_page_1_*.json")
    data = json.loads(page1.read_text("utf-8"))
    for repo in data["body"]:
        if repo["name"] == "web-app":
            repo["size"] = 0
    page1.write_text(json.dumps(data), "utf-8")
    (branch,) = fixture_dev.glob("repos_fixture_dev_web_app_branches_main__*.json")
    payload = json.loads(branch.read_text("utf-8"))
    payload.update(status=404, body={"message": "Branch not found"})
    branch.write_text(json.dumps(payload), "utf-8")
    from tests.fakegh import write_response

    write_response(
        fixture_dev, "/repos/fixture-dev/web-app/commits", {"per_page": "1"}, [{"sha": "b"}]
    )
    result = scan_user(GitHubClient(FixtureTransport(fixture_dev)), "fixture-dev")
    skipped = {s.name: s.skipped for s in result.summaries if s.skipped}
    assert skipped["web-app"] is not None
    assert skipped["web-app"].startswith("not readable")
    assert skipped["empty-repo"] == "empty repository"


# --- fourth review round --------------------------------------------------------------


def test_non_string_poetry_dependency_names_never_raise() -> None:
    assert parse_manifest("pyproject.toml", "[tool.poetry]\ndependencies = [1]\n") == []


def test_toml_comments_are_ignored_for_line_anchors() -> None:
    text = '[project]\ndependencies = [\n  "pytest", # "fastapi"\n  "fastapi>=0.110",\n]\n'
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", text)} == {
        "pytest": 3,
        "fastapi": 4,
    }


def test_cargo_target_table_header_is_anchored() -> None:
    text = '[package]\nname = "x"\n[target.\'cfg(windows)\'.dependencies.axum]\nversion = "0.7"\n'
    assert {d.name: d.line for d in parse_manifest("Cargo.toml", text)} == {"axum": 3}


def test_npm_alias_resolves_to_real_package() -> None:
    text = (
        '{\n  "dependencies": {\n    "my-react": "npm:react@^18",\n    "@s/x": "npm:@s/y@1"\n  }\n}'
    )
    assert {d.name: d.line for d in parse_manifest("package.json", text)} == {
        "react": 3,
        "@s/y": 4,
    }


def test_cargo_package_alias_resolves_to_real_crate() -> None:
    text = '[dependencies]\nmy-axum = { package = "axum", version = "0.7" }\n'
    assert {d.name: d.line for d in parse_manifest("Cargo.toml", text)} == {"axum": 2}


def test_dotted_role_stems_get_distinct_report_names(tmp_path: Path) -> None:
    from roadslug.report import write_reports

    report = build_report(
        user="u",
        role=Role(name="R", required=[Requirement(skill="python")]),
        role_file="r.yml",
        snapshots=[],
        summaries=[],
        notes=[],
        generated_at="t",
        source="s",
    )
    a_md, a_js = write_reports(report, tmp_path, "backend.v1")
    b_md, b_js = write_reports(report, tmp_path, "backend.v2")
    assert len({a_md, a_js, b_md, b_js}) == 4
    assert a_md.name == "u--backend.v1.md"


def test_unhashable_yaml_key_gives_role_error(tmp_path: Path) -> None:
    p = tmp_path / "role.yml"
    p.write_text("? [a, b]\n: 1\nname: X\nrequired: []\n", encoding="utf-8")
    with pytest.raises(RoleError):
        load_role(p)


def test_failing_empty_probe_skips_repo_instead_of_aborting(fixture_dev: Path) -> None:
    from tests.fakegh import write_response

    # empty-repo: branch 404, and the commits probe itself fails with a 500.
    write_response(
        fixture_dev,
        "/repos/fixture-dev/empty-repo/commits",
        {"per_page": "1"},
        {"message": "Server Error"},
        500,
    )
    result = scan_user(GitHubClient(FixtureTransport(fixture_dev)), "fixture-dev")
    skipped = {s.name: s.skipped for s in result.summaries if s.skipped}
    assert skipped["empty-repo"] is not None
    assert skipped["empty-repo"].startswith("not readable")
    assert {s.name for s in result.snapshots} == {"api-service", "web-app"}


# --- fifth review round ---------------------------------------------------------------


def test_csproj_attributes_in_any_order_and_quote_style() -> None:
    text = (
        "<Project Sdk='Microsoft.NET.Sdk.Web'>\n"
        "  <PackageReference Version=\"2.1\" Include='Dapper' />\n"
        '  <PackageReference Include = "xunit" />\n'
        "</Project>\n"
    )
    assert {d.name: d.line for d in parse_manifest("Api.csproj", text)} == {
        "microsoft.net.sdk.web": 1,
        "dapper": 2,
        "xunit": 3,
    }


def test_role_file_with_invalid_utf8_gives_role_error(tmp_path: Path) -> None:
    p = tmp_path / "role.yml"
    p.write_bytes(b"name: \xff\xfe bad\nrequired: []\n")
    with pytest.raises(RoleError, match="UTF-8"):
        load_role(p)


# --- sixth review round ---------------------------------------------------------------


def test_csproj_commented_out_tags_are_ignored() -> None:
    text = (
        "<Project Sdk='Microsoft.NET.Sdk'>\n"
        '  <!-- <PackageReference Include="Dapper" /> -->\n'
        "  <!--\n"
        '  <Project Sdk="Microsoft.NET.Sdk.Web">\n'
        "  -->\n"
        '  <PackageReference Include="xunit" />\n'
        "</Project>\n"
    )
    assert {d.name: d.line for d in parse_manifest("Api.csproj", text)} == {
        "microsoft.net.sdk": 1,
        "xunit": 6,
    }


def test_toml_escaped_quote_does_not_end_string_for_comment_stripping() -> None:
    text = (
        "[project]\n"
        "dependencies = [\n"
        '  "pytest; platform_release == \'a\\"b\'", # "fastapi"\n'
        '  "fastapi>=0.110",\n'
        "]\n"
    )
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", text)} == {
        "pytest": 3,
        "fastapi": 4,
    }


# --- seventh review round -------------------------------------------------------------


def test_toml_brackets_inside_strings_do_not_break_depth() -> None:
    text = '[project]\ndescription = "Example [x"\ndependencies = ["fastapi"]\n'
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", text)} == {"fastapi": 3}


def test_package_json_anchor_only_inside_dependency_sections() -> None:
    text = (
        "{\n"
        '  "scripts": {\n'
        '    "jest": "jest --ci"\n'
        "  },\n"
        '  "devDependencies": {\n'
        '    "jest": "29.0.0"\n'
        "  }\n"
        "}\n"
    )
    assert {d.name: d.line for d in parse_manifest("package.json", text)} == {"jest": 6}


def test_csproj_cdata_markup_is_ignored() -> None:
    text = (
        '<Project Sdk="Microsoft.NET.Sdk">\n'
        "  <Description><![CDATA[\n"
        '    <PackageReference Include="Dapper" />\n'
        "  ]]></Description>\n"
        '  <PackageReference Include="xunit" />\n'
        "</Project>\n"
    )
    assert {d.name: d.line for d in parse_manifest("Api.csproj", text)} == {
        "microsoft.net.sdk": 1,
        "xunit": 5,
    }


def test_largest_root_readme_counts() -> None:
    snap = RepoSnapshot(
        owner="u",
        name="r",
        html_url="https://github.com/u/r",
        commit="a" * 40,
        files=[RepoFile(path="README", size=20), RepoFile(path="README.md", size=4000)],
    )
    docs = [e for e in detect(snap) if e.skill == "documentation"]
    assert len(docs) == 1
    assert not docs[0].inferred
    assert docs[0].path == "README.md"


def test_tool_config_anchors_to_table_header() -> None:
    text = (
        "[project]\n"
        'description = "see tool.ruff and tool.mypy docs"\n'
        "# tool.ruff is configured below\n"
        "[tool.ruff]\n"
        "line-length = 100\n"
        "[tool.mypy.overrides]\n"
        "x = 1\n"
    )
    snap = RepoSnapshot(
        owner="u",
        name="r",
        html_url="https://github.com/u/r",
        commit="a" * 40,
        files=[RepoFile(path="pyproject.toml", size=10)],
        manifests={"pyproject.toml": text},
    )
    urls = {e.skill: e.url for e in detect(snap) if e.path == "pyproject.toml"}
    assert urls["linting"].endswith("#L4")
    assert urls["static-typing"].endswith("#L6")


# --- eighth review round --------------------------------------------------------------


def test_multiline_toml_string_content_is_not_structure() -> None:
    text = (
        "[project]\n"
        'name = "svc"\n'
        'readme-text = """\n'
        "[project]\n"
        'dependencies = ["fastapi"]\n'
        '"""\n'
        'dependencies = ["fastapi>=0.110"]\n'
    )
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", text)} == {"fastapi": 7}


def test_cargo_metadata_tables_are_not_dependency_tables() -> None:
    text = '[package.metadata.dependencies]\naxum = "docs only"\n[dependencies]\naxum = "0.7"\n'
    assert {d.name: d.line for d in parse_manifest("Cargo.toml", text)} == {"axum": 4}


def test_csproj_framework_reference_is_read() -> None:
    text = (
        '<Project Sdk="Microsoft.NET.Sdk">\n'
        '  <FrameworkReference Include="Microsoft.AspNetCore.App" />\n'
        "</Project>\n"
    )
    deps = {d.name: d.line for d in parse_manifest("Api.csproj", text)}
    assert deps["microsoft.aspnetcore.app"] == 2


# --- ninth review round ---------------------------------------------------------------


def test_csproj_multiple_sdks_are_split() -> None:
    text = (
        '<Project Sdk="Microsoft.NET.Sdk; Microsoft.NET.Sdk.Web/8.0.100">\n'
        '  <PackageReference Include="Dapper" />\n'
        "</Project>\n"
    )
    assert {d.name: d.line for d in parse_manifest("Api.csproj", text)} == {
        "dapper": 2,
        "microsoft.net.sdk": 1,
        "microsoft.net.sdk.web": 1,
    }


# --- tenth review round ---------------------------------------------------------------


def test_deeply_nested_manifest_is_treated_as_unreadable() -> None:
    text = '{"dependencies": ' + "[" * 100_000 + "]" * 100_000 + "}"
    assert parse_manifest("package.json", text) == []


def test_csproj_quoted_gt_does_not_end_the_tag() -> None:
    text = (
        "<Project>\n  <PackageReference Condition=\"'1' > '0'\" Include=\"Dapper\" />\n</Project>\n"
    )
    assert {d.name: d.line for d in parse_manifest("Api.csproj", text)} == {"dapper": 2}


def test_csproj_attribute_name_inside_another_value_is_ignored() -> None:
    text = (
        '<Project>\n  <PackageReference Label="Include=\'Fake\'" Include="Dapper" />\n</Project>\n'
    )
    assert [d.name for d in parse_manifest("Api.csproj", text)] == ["dapper"]


def test_role_stems_that_sanitize_alike_get_distinct_names(tmp_path: Path) -> None:
    from roadslug.report import write_reports

    report = build_report(
        user="u",
        role=Role(name="R", required=[Requirement(skill="python")]),
        role_file="r.yml",
        snapshots=[],
        summaries=[],
        notes=[],
        generated_at="t",
        source="s",
    )
    names = {
        write_reports(report, tmp_path, stem)[0].name
        for stem in ["backend engineer", "backend-engineer", "rôle", "rôlé", "ä", "ö"]
    }
    assert len(names) == 6
    assert "u--backend-engineer.md" in names  # an already-safe stem keeps its name


def test_409_from_branch_without_empty_commit_list_is_not_empty(fixture_dev: Path) -> None:
    from tests.fakegh import write_response

    (branch,) = fixture_dev.glob("repos_fixture_dev_web_app_branches_main__*.json")
    payload = json.loads(branch.read_text("utf-8"))
    payload.update(status=409, body={"message": "Conflict"})
    branch.write_text(json.dumps(payload), "utf-8")
    write_response(
        fixture_dev, "/repos/fixture-dev/web-app/commits", {"per_page": "1"}, [{"sha": "b"}]
    )
    result = scan_user(GitHubClient(FixtureTransport(fixture_dev)), "fixture-dev")
    skipped = {s.name: s.skipped for s in result.summaries if s.skipped}
    assert skipped["web-app"] is not None
    assert skipped["web-app"].startswith("not readable")
    assert skipped["empty-repo"] == "empty repository"


# --- eleventh review round ------------------------------------------------------------


def test_deeply_nested_pyproject_does_not_abort_detect() -> None:
    text = "x = " + "[" * 100_000 + "]" * 100_000 + "\n"
    snap = RepoSnapshot(
        owner="u",
        name="r",
        html_url="https://github.com/u/r",
        commit="a" * 40,
        files=[RepoFile(path="pyproject.toml", size=len(text))],
        manifests={"pyproject.toml": text},
    )
    detect(snap)  # must not raise RecursionError


def test_line_breaks_in_evidence_detail_cannot_forge_markdown() -> None:
    from roadslug.report import _evidence_line

    ev = Evidence(
        skill="python",
        repo="r",
        kind="file",
        url="https://github.com/u/r/blob/a/x.py",
        detail="x.py\n\n# forged section\r\nz\x00.py",
        inferred=False,
    )
    line = _evidence_line(ev)
    assert "\n" not in line and "\r" not in line and "\x00" not in line
    assert "forged section" in line


def test_digest_suffixed_names_cannot_collide_with_safe_stems(tmp_path: Path) -> None:
    import hashlib

    from roadslug.report import write_reports

    report = build_report(
        user="u",
        role=Role(name="R", required=[Requirement(skill="python")]),
        role_file="r.yml",
        snapshots=[],
        summaries=[],
        notes=[],
        generated_at="t",
        source="s",
    )
    d = hashlib.sha256(b"backend engineer").hexdigest()[:8]
    stems = ["backend engineer", f"backend-engineer-{d}", f"backend-engineer~{d}"]
    assert len({write_reports(report, tmp_path, s)[0].name for s in stems}) == 3


# --- twelfth review round -------------------------------------------------------------


def test_cargo_target_predicate_with_quoted_dot_keeps_line_anchor() -> None:
    text = "\n".join(
        [
            "[package]",
            'name = "x"',
            "",
            """[target.'cfg(target_feature = "sse4.2")'.dependencies]""",
            'serde = "1"',
            "",
        ]
    )
    assert {d.name: d.line for d in parse_manifest("Cargo.toml", text)} == {"serde": 5}


def test_escaped_triple_quote_does_not_end_multiline_string() -> None:
    text = (
        "[project]\n"
        'name = "x"\n'
        'description = """\n'
        r'a \""" b' + "\n"
        'dependencies = ["flask"]\n'
        '"""\n'
        'dependencies = ["flask"]\n'
    )
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", text)} == {"flask": 7}


def test_case_only_role_stems_get_distinct_names_case_insensitively(tmp_path: Path) -> None:
    from roadslug.report import write_reports

    report = build_report(
        user="u",
        role=Role(name="R", required=[Requirement(skill="python")]),
        role_file="r.yml",
        snapshots=[],
        summaries=[],
        notes=[],
        generated_at="t",
        source="s",
    )
    names = [write_reports(report, tmp_path, s)[0].name for s in ["Backend", "backend", "BACKEND"]]
    assert len({n.lower() for n in names}) == 3
    assert "u--backend.md" in names


# --- thirteenth review round ----------------------------------------------------------


def test_escaped_json_dependency_key_keeps_line_anchor() -> None:
    text = '{\n  "name": "x",\n  "dependencies": {\n    "\\u0072eact": "^18"\n  }\n}\n'
    assert {d.name: d.line for d in parse_manifest("package.json", text)} == {"react": 4}


def test_markdown_in_limitation_notes_is_literal() -> None:
    from roadslug.report import to_markdown

    report = build_report(
        user="u",
        role=Role(name="R", required=[Requirement(skill="python")]),
        role_file="r.yml",
        snapshots=[],
        summaries=[],
        notes=["r: could not read [click](https://attacker.example)/*x*/package.json (404)."],
        generated_at="t",
        source="s",
    )
    md = to_markdown(report)
    assert "[click](https://attacker.example)" not in md
    assert r"\[click\](https://attacker.example)/\*x\*/package.json" in md


# --- fourteenth review round ----------------------------------------------------------


def test_poetry_lookalike_table_does_not_take_the_line_anchor() -> None:
    text = (
        "[tool.poetryfoo.dependencies]\n"
        'flask = "x"\n'
        "\n"
        "[tool.poetry.dependencies]\n"
        'flask = "^3"\n'
        "\n"
        "[tool.poetry.group.dev.dependencies]\n"
        'pytest = "^8"\n'
    )
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", text)} == {
        "flask": 5,
        "pytest": 8,
    }


def test_many_escaped_triple_quotes_scan_in_linear_time() -> None:
    import time

    body = (chr(92) + '"""x') * 100_000
    text = '[project]\ndescription = """' + body + '"""\ndependencies = ["flask"]\n'
    from roadslug.detect import _toml_code_lines

    start = time.perf_counter()
    _toml_code_lines(text)  # our scanner only; tomllib's own parse is not timed
    assert time.perf_counter() - start < 0.5
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", text)} == {"flask": 3}


# --- fifteenth review round -----------------------------------------------------------


def test_cargo_dotted_dependency_key_keeps_line_anchor() -> None:
    text = (
        '[package]\nname = "x"\n\n[dependencies]\naxum.workspace = true\n"serde" . version = "1"\n'
    )
    assert {d.name: d.line for d in parse_manifest("Cargo.toml", text)} == {
        "axum": 5,
        "serde": 6,
    }


# --- sixteenth review round -----------------------------------------------------------


def test_hash_inside_single_line_triple_quoted_string_is_not_a_comment() -> None:
    text = '[project]\ndescription = """text " # text"""\ndependencies = ["flask"]\n'
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", text)} == {"flask": 3}


def test_csproj_anchor_ignores_non_dependency_elements() -> None:
    text = (
        "<Project>\n"
        '  <None Include="Dapper" />\n'
        "  <PackageReference\n"
        '    Version="1" Include="Dapper" />\n'
        "</Project>\n"
    )
    assert {d.name: d.line for d in parse_manifest("Api.csproj", text)} == {"dapper": 4}


def test_editable_and_vcs_requirements_are_detected() -> None:
    text = (
        "-e git+https://example.com/repo.git#egg=fastapi\n"
        "git+https://example.com/other.git@v1#egg=celery&subdirectory=src\n"
        "-r base.txt\n"
        "flask  # web framework\n"
    )
    assert {d.name: d.line for d in parse_manifest("requirements.txt", text)} == {
        "fastapi": 1,
        "celery": 2,
        "flask": 4,
    }


# --- seventeenth review round ---------------------------------------------------------


def test_parenthesized_gemfile_declarations_are_detected() -> None:
    text = 'source "https://rubygems.org"\ngem("rspec")\ngem( "pg", "~> 1")\ngem "rails"\n'
    assert {d.name: d.line for d in parse_manifest("Gemfile", text)} == {
        "rspec": 2,
        "pg": 3,
        "rails": 4,
    }


# --- eighteenth review round ----------------------------------------------------------


def test_python_names_are_normalised_per_pep_503() -> None:
    text = "Pytest.Playwright>=0.4\nzope_interface\n"
    assert [d.name for d in parse_manifest("requirements.txt", text)] == [
        "pytest-playwright",
        "zope-interface",
    ]
    snap = RepoSnapshot(
        owner="u",
        name="r",
        html_url="https://github.com/u/r",
        commit="a" * 40,
        files=[RepoFile(path="requirements.txt", size=len(text))],
        manifests={"requirements.txt": text},
    )
    assert any("pytest-playwright" in e.detail for e in detect(snap))


def test_non_python_names_keep_their_dots() -> None:
    text = '<Project Sdk="Microsoft.NET.Sdk.Web" />\n'
    assert [d.name for d in parse_manifest("Api.csproj", text)] == ["microsoft.net.sdk.web"]


def test_dotted_project_dependency_assignment_keeps_line_anchor() -> None:
    top = 'title = "x"\nproject.name = "x"\nproject.dependencies = ["fastapi"]\n'
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", top)} == {"fastapi": 3}
    under = '[project]\nname = "x"\noptional-dependencies.dev = ["flask"]\n'
    assert {d.name: d.line for d in parse_manifest("pyproject.toml", under)} == {"flask": 3}
