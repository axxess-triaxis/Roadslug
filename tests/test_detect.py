from __future__ import annotations

import pytest

from roadslug.detect import detect, is_manifest, is_test_file, parse_manifest
from roadslug.models import Evidence, RepoFile, RepoSnapshot

SHA = "c" * 40


def snap(
    files: dict[str, int],
    manifests: dict[str, str] | None = None,
    languages: dict[str, int] | None = None,
) -> RepoSnapshot:
    return RepoSnapshot(
        owner="dev",
        name="repo",
        html_url="https://github.com/dev/repo",
        commit=SHA,
        files=[RepoFile(path=p, size=s) for p, s in files.items()],
        manifests=manifests or {},
        languages=languages or {},
    )


def by_skill(evidence: list[Evidence], skill: str) -> list[Evidence]:
    return [e for e in evidence if e.skill == skill]


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("tests/test_api.py", True),
        ("pkg/api_test.py", True),
        ("src/button.test.tsx", True),
        ("src/util.spec.js", True),
        ("internal/server_test.go", True),
        ("Api.Tests/UserServiceTests.cs", True),
        ("spec/user_spec.rb", True),
        ("test/helpers.ts", True),
        ("tests/data.json", False),
        ("src/testing_utils.py", False),
        ("src/contest.py", False),
    ],
)
def test_is_test_file(path: str, expected: bool) -> None:
    assert is_test_file(path) is expected


def test_is_manifest_skips_vendored_and_deep_paths() -> None:
    assert is_manifest("package.json")
    assert is_manifest("services/api/pyproject.toml")
    assert is_manifest("src/Api/Api.csproj")
    assert is_manifest("requirements-dev.txt")
    assert not is_manifest("node_modules/react/package.json")
    assert not is_manifest("a/b/c/d/package.json")


def test_parse_package_json_with_line_numbers() -> None:
    text = '{\n  "dependencies": {\n    "react": "^18"\n  },\n  "devDependencies": {"jest": "1"}\n}'
    deps = {d.name: d.line for d in parse_manifest("package.json", text)}
    assert deps == {"react": 3, "jest": 5}


def test_parse_pyproject_pep621_groups_and_poetry() -> None:
    text = """
[project]
dependencies = ["FastAPI[all]>=0.1", "psycopg[binary]"]
[project.optional-dependencies]
docs = ["mkdocs"]
[dependency-groups]
dev = ["pytest", {include-group = "docs"}]
[tool.poetry.dependencies]
python = "^3.12"
Django = "^5"
"""
    names = {d.name for d in parse_manifest("pyproject.toml", text)}
    assert names == {"fastapi", "psycopg", "mkdocs", "pytest", "django"}


def test_parse_go_mod() -> None:
    gomod = (
        "module x\n\nrequire github.com/gin-gonic/gin v1.10.0\n"
        "require (\n\tgorm.io/gorm v1.25.0 // indirect\n)\n"
    )
    names = {d.name for d in parse_manifest("go.mod", gomod)}
    assert names == {"github.com/gin-gonic/gin", "gorm.io/gorm"}


def test_parse_cargo_csproj_requirements_gemfile() -> None:
    cargo = '[dependencies]\naxum = "0.7"\ntokio = { version = "1" }\n'
    cargo += '[dev-dependencies]\nproptest = "1"\n'
    assert {d.name for d in parse_manifest("Cargo.toml", cargo)} == {"axum", "tokio", "proptest"}
    csproj = (
        '<Project Sdk="Microsoft.NET.Sdk.Web">\n'
        '<PackageReference Include="Dapper" Version="2.1" />\n</Project>'
    )
    assert {d.name for d in parse_manifest("Api.csproj", csproj)} == {
        "microsoft.net.sdk.web",
        "dapper",
    }
    reqs = "# comment\nflask==3.0\n-r base.txt\nSQLAlchemy>=2 ; python_version>'3'\n"
    assert {d.name for d in parse_manifest("requirements.txt", reqs)} == {"flask", "sqlalchemy"}
    gemfile = "source 'https://rubygems.org'\ngem 'rails', '~> 7'\ngem \"rspec\"\n"
    assert {d.name for d in parse_manifest("Gemfile", gemfile)} == {"rails", "rspec"}


def test_parse_manifest_tolerates_garbage() -> None:
    assert parse_manifest("package.json", "{not json") == []
    assert parse_manifest("pyproject.toml", "[[[") == []


def test_language_file_is_direct_and_permalinked() -> None:
    ev = by_skill(detect(snap({"src/b.py": 10, "a.py": 10})), "python")
    assert len(ev) == 1
    assert not ev[0].inferred
    assert ev[0].url == f"https://github.com/dev/repo/blob/{SHA}/a.py"
    assert ev[0].detail == "2 Python files: a.py (+1 more)"


def test_language_stats_without_files_is_inferred_with_reason() -> None:
    ev = by_skill(detect(snap({"README.md": 900}, languages={"Go": 4000})), "go")
    assert len(ev) == 1
    assert ev[0].inferred
    assert ev[0].kind == "language-stats"
    assert ev[0].reason is not None
    assert "no matching" in ev[0].reason


def test_vendored_files_are_ignored() -> None:
    ev = detect(snap({"node_modules/x/index.js": 10, "vendor/y.go": 5}))
    assert by_skill(ev, "javascript") == []
    assert by_skill(ev, "go") == []


def test_practices_detected_from_files() -> None:
    ev = detect(
        snap(
            {
                ".github/workflows/ci.yml": 100,
                "Dockerfile": 100,
                "LICENSE": 1000,
                "docs/LICENSE": 1000,
                "tests/test_x.py": 10,
                "infra/main.tf": 10,
                ".github/dependabot.yml": 10,
                "playwright.config.ts": 10,
                "db/migrations/0001_init.sql": 10,
                "openapi.yaml": 10,
                "eslint.config.js": 10,
                "tsconfig.json": 10,
            }
        )
    )
    direct = {e.skill for e in ev if not e.inferred}
    assert {
        "ci",
        "containers",
        "license",
        "testing",
        "terraform",
        "dependency-automation",
        "e2e-testing",
        "sql-databases",
        "rest-api",
        "linting",
        "static-typing",
    } <= direct
    (ci,) = by_skill(ev, "ci")
    assert ci.kind == "workflow"
    (lic,) = by_skill(ev, "license")
    assert lic.path == "LICENSE"


def test_short_readme_is_inferred_long_readme_is_direct() -> None:
    (short,) = by_skill(detect(snap({"README.md": 100})), "documentation")
    assert short.inferred
    assert short.reason
    (long,) = by_skill(detect(snap({"README.md": 2000})), "documentation")
    assert not long.inferred


def test_dependencies_direct_and_inferred_with_line_anchor() -> None:
    pyproject = (
        '[project]\ndependencies = [\n  "fastapi",\n  "sqlalchemy",\n]\n'
        "[tool.mypy]\nstrict = true\n"
    )
    ev = detect(snap({"pyproject.toml": 10, "app.py": 10}, {"pyproject.toml": pyproject}))
    (fastapi,) = by_skill(ev, "fastapi")
    assert not fastapi.inferred
    assert fastapi.url.endswith("/pyproject.toml#L3")
    (rest,) = by_skill(ev, "rest-api")
    assert rest.inferred
    assert rest.reason is not None
    assert "fastapi" in rest.reason
    (sql,) = by_skill(ev, "sql-databases")
    assert sql.inferred
    assert sql.url.endswith("#L4")
    (typing,) = by_skill(ev, "static-typing")
    assert typing.url.endswith("#L6")
    assert not typing.inferred


def test_direct_evidence_shadows_inferred_in_same_repo() -> None:
    ev = detect(
        snap({"schema.sql": 10, "requirements.txt": 10}, {"requirements.txt": "psycopg2\n"})
    )
    sql = by_skill(ev, "sql-databases")
    assert len(sql) == 1
    assert not sql[0].inferred


def test_every_inferred_item_has_a_reason() -> None:
    ev = detect(
        snap(
            {"README.md": 10, "package.json": 10},
            {"package.json": '{"dependencies": {"express": "4", "jest": "1"}}'},
            {"Ruby": 10},
        )
    )
    inferred = [e for e in ev if e.inferred]
    assert len(inferred) >= 3
    assert all(e.reason for e in inferred)
