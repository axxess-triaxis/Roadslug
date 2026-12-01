"""Detectors: turn a RepoSnapshot into Evidence.

Rules of evidence:
* direct evidence points at a file, workflow or manifest line that itself shows
  the skill;
* inferred evidence (``inferred=True``) always carries a ``reason``.
"""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from roadslug.models import Evidence, EvidenceKind, RepoFile, RepoSnapshot
from roadslug.skills import SKILLS

VENDORED_DIRS = frozenset(
    {
        "node_modules",
        "vendor",
        "dist",
        "build",
        ".venv",
        "venv",
        "third_party",
        "site-packages",
        "bower_components",
        ".next",
        "target",
        "bin",
        "obj",
    }
)
MANIFEST_NAMES = frozenset({"package.json", "pyproject.toml", "go.mod", "Cargo.toml", "Gemfile"})
MAX_MANIFEST_DEPTH = 3
MIN_README_BYTES = 500


def is_vendored(path: str) -> bool:
    return any(part in VENDORED_DIRS for part in PurePosixPath(path).parts[:-1])


def is_manifest(path: str) -> bool:
    p = PurePosixPath(path)
    if is_vendored(path) or len(p.parts) > MAX_MANIFEST_DEPTH:
        return False
    name = p.name
    return (
        name in MANIFEST_NAMES
        or name.endswith(".csproj")
        or bool(re.fullmatch(r"requirements[\w.-]*\.txt", name))
    )


# --- manifest parsing ---------------------------------------------------------------


@dataclass(frozen=True)
class Dependency:
    name: str
    manifest: str
    line: int | None


def _norm(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def _pep503(name: str) -> str:
    """Python distribution names: runs of `-`, `_` and `.` are equivalent (PEP 503)."""
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def _is_python_manifest(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return name == "pyproject.toml" or name.startswith("requirements")


_PEP508_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


def _pep508(spec: object) -> str | None:
    if not isinstance(spec, str):
        return None
    m = _PEP508_NAME.match(spec)
    return m.group(1) if m else None


_EGG = re.compile(r"[#&]egg=([A-Za-z0-9][A-Za-z0-9._-]*)")
_VCS_URL = re.compile(r"^(git|hg|svn|bzr)\+", re.IGNORECASE)


def _requirement_name(raw: str) -> str | None:
    """Package name from one requirements line, including `-e`/VCS `#egg=` forms."""
    line = raw.strip()
    m = re.match(r"(-e|--editable)(\s+|=)(\S+)", line)
    target = m.group(3) if m else (line.split()[0] if _VCS_URL.match(line) else None)
    if target is not None:
        egg = _EGG.search(target)
        return egg.group(1) if egg else None
    line = re.split(r"(?:^|\s)#", line, maxsplit=1)[0].strip()  # pip: `#` after space
    if not line or line.startswith("-"):
        return None  # other options: -r, -c, --index-url, ...
    return _pep508(line)


_TOML_TABLE = re.compile(r"^\s*\[\[?\s*([^\]]+?)\s*\]\]?\s*$")
_TOML_KEY = re.compile(r"^\s*[\"']?([\w.-]+)[\"']?\s*=")


def _strip_toml_comment(line: str) -> str:
    """Drop a `# comment`, ignoring `#` inside quoted strings.

    Basic strings ("...") honour backslash escapes; literal strings ('...') do not.
    """
    quote: str | None = None
    escaped = False
    i, size = 0, len(line)
    while i < size:
        ch = line[i]
        if quote is None and line.startswith(('"""', "'''"), i):
            end = _find_closer(line, line[i : i + 3], i + 3)
            if end < 0:
                return line  # opens a multi-line string; the caller handles it
            i = end + 3
            continue
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            return line[:i]
        i += 1
    return line


def _toml_dependency_lines(text: str, manifest: str) -> set[int]:
    """Line numbers that sit inside a dependency declaration of a TOML manifest.

    A small line scanner (tables, keys, bracket depth), so a package name that
    appears in `description` or `keywords` is never taken for its declaration.
    """
    lines: set[int] = set()
    table, raw_table, key, depth = "", "", "", 0
    for i, line in enumerate(_toml_code_lines(text), start=1):
        if depth == 0:
            if m := _TOML_TABLE.match(line):
                raw_table = m.group(1)  # quotes kept: Cargo cfg predicates may hold dots
                table = raw_table.replace('"', "").replace("'", "")
                key = ""
                if manifest == "Cargo.toml" and _cargo_dep_table(raw_table):
                    lines.add(i)  # [dependencies.axum] names the crate in its header
                continue
            if m := _TOML_KEY.match(line):
                key = m.group(1)
        if _in_dependency_context(manifest, raw_table if manifest == "Cargo.toml" else table, key):
            lines.add(i)
        code = _blank_toml_strings(line)  # brackets inside "..." are not structure
        depth = max(0, depth + code.count("[") - code.count("]"))
    return lines


def _blank_toml_strings(line: str) -> str:
    """The line with the contents of quoted strings removed (quotes kept)."""
    out: list[str] = []
    quote: str | None = None
    escaped = False
    for ch in line:
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                quote = None
                out.append(ch)
        else:
            if ch in "\"'":
                quote = ch
            out.append(ch)
    return "".join(out)


def _toml_table_line(text: str, table: str) -> int | None:
    """Line of the `[table]` (or `[table.sub]`, `[[table...]]`) header, if any."""
    rx = re.compile(rf"^\s*\[\[?\s*{re.escape(table)}\s*(\.|\])")
    for i, line in enumerate(_toml_code_lines(text), start=1):
        if rx.match(line):
            return i
    return None


_NPM_SECTIONS = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")


def _json_dependency_keys(text: str) -> list[tuple[int, str]]:
    """(line, decoded key) for keys directly inside a top-level npm dependency section.

    A small JSON tokenizer (strings, braces, line numbers), so a `scripts` entry
    or `description` that mentions a package never counts as its declaration.
    """
    keys: list[tuple[int, str]] = []
    stack: list[str | None] = []
    pending: str | None = None
    line, i, size = 1, 0, len(text)
    while i < size:
        ch = text[i]
        if ch == "\n":
            line += 1
        elif ch == '"':
            j = i + 1
            while j < size and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            k = j + 1
            while k < size and text[k] in " \t\r\n":
                k += 1
            if k < size and text[k] == ":":
                pending = _json_key(text[i + 1 : j])
                if len(stack) == 2 and stack[-1] in _NPM_SECTIONS:
                    keys.append((line, pending))
            i = j
        elif ch == "{":
            stack.append(pending)
            pending = None
        elif ch == "}" and stack:
            stack.pop()
        elif ch == ",":
            pending = None
        i += 1
    return keys


def _json_key(raw: str) -> str:
    """Decode JSON escapes (such as unicode escapes) so a key matches its parsed name."""
    try:
        return str(json.loads('"' + raw + '"'))
    except ValueError:
        return raw


_CARGO_DEP_KINDS = frozenset({"dependencies", "dev-dependencies", "build-dependencies"})


def _cargo_dep_table(table: str) -> bool:
    """[dependencies], [dev-dependencies.x], [workspace.dependencies],
    [target.'cfg(..)'.dependencies] - but not e.g. [package.metadata.dependencies]."""
    # Split on dots outside quotes: a cfg predicate may contain "sse4.2".
    parts = [q.strip("\"'") for q in re.findall(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'|[^.\"'\s]+", table)]
    if not parts:
        return False
    if parts[0] in _CARGO_DEP_KINDS:
        return True
    if parts[0] == "workspace":
        return len(parts) > 1 and parts[1] == "dependencies"
    if parts[0] == "target":
        return any(p in _CARGO_DEP_KINDS for p in parts[2:3])
    return False


def _toml_code_lines(text: str) -> list[str]:
    """Each line with `# comments` removed and multi-line string bodies blanked.

    Keeps one entry per source line, so indexes still map to line numbers. Text
    inside a multi-line string (\"\"\"...\"\"\" or '''...''') is never treated
    as a table header, key or dependency.
    """
    out: list[str] = []
    in_multi: str | None = None
    for raw in text.splitlines():
        line = raw
        if in_multi:
            end = _find_closer(line, in_multi, 0)
            if end < 0:
                out.append("")
                continue
            line = " " * (end + 3) + line[end + 3 :]  # keep what follows the closer
            in_multi = None
        code = _strip_toml_comment(line)
        for delim in ('"""', "'''"):
            start = code.find(delim)
            if start >= 0 and _find_closer(code, delim, start + 3) < 0:
                in_multi = delim
                code = code[: start + 3]
                break
        out.append(code)
    return out


def _find_closer(line: str, delim: str, pos: int) -> int:
    """Next `delim` at or after `pos`; in basic strings a backslash-escaped quote is skipped."""
    while True:
        i = line.find(delim, pos)
        if i < 0 or delim != '"""':
            return i
        k = i - 1  # count backslashes backwards; slicing the prefix is quadratic
        while k >= 0 and line[k] == "\\":
            k -= 1
        if (i - 1 - k) % 2 == 0:
            return i
        pos = i + 1


# Poetry dependency tables: dependencies, dev-dependencies, group.<name>.dependencies
_POETRY_DEP_TABLE = re.compile(
    r"tool\.poetry\.(dependencies|dev-dependencies|group\.[^.]+\.dependencies)"
)


def _in_dependency_context(manifest: str, table: str, key: str) -> bool:
    if manifest == "Cargo.toml":
        return _cargo_dep_table(table)
    # A dotted key is the same as a table: `project.dependencies = [...]` at top level,
    # or `optional-dependencies.dev = [...]` under [project].
    full = ".".join(part for part in (table, key) if part)
    return (
        full == "project.dependencies"
        or full.startswith(("project.optional-dependencies.", "dependency-groups."))
        or table in ("project.optional-dependencies", "dependency-groups")
        or _POETRY_DEP_TABLE.fullmatch(table) is not None
    )


def _line_of(text: str, needle: str, manifest: str | None = None) -> int | None:
    """Line number of the line that *declares* `needle` in a manifest.

    For a known manifest type only the declaration form counts (a JSON key, a
    PEP 508 string or TOML key inside a dependency table, `require x`,
    `Include="x"`, `gem 'x'`). If it cannot be found the result is None, so the
    evidence links to the file without a line rather than to an unrelated line.
    With no manifest type, the first word match anywhere is returned.
    """
    n = re.escape(needle)
    end = r"(?=[\s\[<>=!~;,@\"']|$)"
    # `axum = ...` or a dotted key under the crate, e.g. `axum.workspace = true`.
    toml_key = rf"^\s*[\"']?{n}[\"']?\s*(\.[^=]*)?="
    allowed: set[int] | None = None
    if manifest in ("pyproject.toml", "Cargo.toml"):
        allowed = _toml_dependency_lines(text, manifest)
    elif manifest == "package.json":
        # Compare decoded keys, so an escaped spelling still finds its own line.
        want = needle.lower()
        return next((ln for ln, k in _json_dependency_keys(text) if k.lower() == want), None)
    decl: list[str] | None = {
        "pyproject.toml": [rf"[\"']{n}{end}", toml_key],
        "Cargo.toml": [toml_key, rf"^\s*\[.*dependencies\.[\"']?{n}[\"']?\]"],
        "go.mod": [rf"^\s*(require\s+)?{n}\s"],
        "Gemfile": [rf"^\s*gem(\s+|\s*\(\s*)[\"']{n}[\"']"],
    }.get(manifest or "")
    if manifest and manifest.endswith(".csproj"):
        return _csproj_line(_strip_xml_comments(text), needle)
    elif manifest and manifest.startswith("requirements"):
        decl = [rf"^\s*{n}{end}", rf"[#&]egg={n}(?![\w.-])"]
    patterns = decl if decl is not None else [rf"(?<![\w@/.-]){n}(?![\w-])"]
    lines = text.splitlines()
    if allowed is not None:  # TOML: never match inside a comment
        lines = _toml_code_lines(text)
    elif manifest and manifest.endswith(".csproj"):  # XML: never match inside <!-- -->
        lines = _strip_xml_comments(text).splitlines()
    for pattern in patterns:
        rx = re.compile(pattern, re.IGNORECASE)
        for i, line in enumerate(lines, start=1):
            if (allowed is None or i in allowed) and rx.search(line):
                return i
    return None


def parse_manifest(path: str, text: str) -> list[Dependency]:
    """Return declared dependencies for a known manifest type (best effort)."""
    name = PurePosixPath(path).name
    names: list[str] = []
    # (real package name, name as declared in the file) for aliased dependencies
    aliased: list[tuple[str, str]] = []
    try:
        if name == "package.json":
            data = json.loads(text)
            for key in (
                "dependencies",
                "devDependencies",
                "peerDependencies",
                "optionalDependencies",
            ):
                aliased.extend(_npm_pairs(data.get(key) or {}))
        elif name == "pyproject.toml":
            names = _pyproject_deps(tomllib.loads(text))
        elif name == "Cargo.toml":
            data = tomllib.loads(text)
            tables = [data, *(data.get("target") or {}).values()]  # [target.'cfg(..)'.deps]
            for table in tables:
                for key in ("dependencies", "dev-dependencies", "build-dependencies"):
                    aliased.extend(_cargo_pairs(table.get(key) or {}))
            aliased.extend(_cargo_pairs((data.get("workspace") or {}).get("dependencies") or {}))
        elif name == "go.mod":
            names = _gomod_deps(text)
        elif name.endswith(".csproj"):
            xml = _strip_xml_comments(text)
            names = _xml_attrs(xml, "PackageReference", "Include")
            names += _xml_attrs(xml, "FrameworkReference", "Include")
            # Sdk may list several SDKs, `;`-separated, each with an optional `/version`.
            for sdks in _xml_attrs(xml, "Project", "Sdk"):
                names += _sdk_names(sdks)
        elif name == "Gemfile":
            # `gem "x"` or the call form `gem("x")`
            names = re.findall(r"^\s*gem(?:\s+|\s*\(\s*)['\"]([^'\"]+)['\"]", text, re.MULTILINE)
        elif name.startswith("requirements"):
            for raw in text.splitlines():
                n = _requirement_name(raw)
                if n:
                    names.append(n)
    # TOMLDecodeError is a ValueError; deeply nested JSON or TOML raises RecursionError.
    except (ValueError, TypeError, AttributeError, RecursionError):
        return []
    aliased += [(n, n) for n in names]
    seen: set[str] = set()
    deps: list[Dependency] = []
    for real, declared in aliased:
        if not isinstance(real, str) or not isinstance(declared, str) or not real.strip():
            continue  # malformed manifests can put numbers or tables here
        key = _pep503(real) if _is_python_manifest(path) else _norm(real)
        if key in seen:
            continue
        seen.add(key)
        deps.append(Dependency(key, path, _line_of(text, declared, name)))
    return deps


def _strip_xml_comments(text: str) -> str:
    """Blank out `<!-- ... -->`, keeping its newlines so line numbers stay true."""
    return re.sub(
        r"<!--.*?-->|<!\[CDATA\[.*?\]\]>",
        lambda m: "\n" * m.group(0).count("\n"),
        text,
        flags=re.DOTALL,
    )


def _xml_tag_attrs(text: str, element: str) -> list[tuple[int, str, str]]:
    """(offset, name, value) for each attribute on every `<element ...>` tag.

    Quote-aware: a `>` inside a quoted value does not end the tag, and attributes are
    walked left to right so a name inside another value is never matched.
    """
    found: list[tuple[int, str, str]] = []
    for tag in re.finditer(rf"<{element}\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*>", text):
        for m in re.finditer(r"([\w.:-]+)\s*=\s*([\"'])(.*?)\2", tag.group(0), re.DOTALL):
            found.append((tag.start() + m.start(), m.group(1), m.group(3)))
    return found


def _sdk_names(value: str) -> list[str]:
    """`Sdk` may list several SDKs, `;`-separated, each with an optional `/version`."""
    return [p.split("/")[0].strip() for p in value.split(";") if p.strip()]


def _csproj_line(xml: str, needle: str) -> int | None:
    """Line of the dependency element that declares `needle`, never e.g. `<None>`."""
    want = needle.lower()
    hits = [
        off
        for el in ("PackageReference", "FrameworkReference")
        for off, name, value in _xml_tag_attrs(xml, el)
        if name == "Include" and value.strip().lower() == want
    ]
    hits += [
        off
        for off, name, value in _xml_tag_attrs(xml, "Project")
        if name == "Sdk" and want in (s.lower() for s in _sdk_names(value))
    ]
    return xml.count("\n", 0, min(hits)) + 1 if hits else None


def _xml_attrs(text: str, element: str, attr: str) -> list[str]:
    """Values of `attr` on every `<element ...>` tag, in any order or quote style."""
    return [value for _, name, value in _xml_tag_attrs(text, element) if name == attr]


def _npm_pairs(section: dict[str, Any]) -> list[tuple[str, str]]:
    """`"my-react": "npm:react@^18"` declares react under the alias my-react."""
    pairs: list[tuple[str, str]] = []
    for declared, spec in section.items():
        real = declared
        if isinstance(spec, str) and spec.startswith("npm:"):
            target = spec[4:]
            at = target.find("@", 1)  # skip the @ of a scoped name
            real = target[:at] if at > 0 else target
        pairs.append((real, declared))
    return pairs


def _cargo_pairs(section: dict[str, Any]) -> list[tuple[str, str]]:
    """`my-axum = { package = "axum" }` declares the axum crate as my-axum."""
    pairs: list[tuple[str, str]] = []
    for declared, spec in section.items():
        real = spec.get("package") if isinstance(spec, dict) else None
        pairs.append((real if isinstance(real, str) else declared, declared))
    return pairs


def _pyproject_deps(data: dict[str, Any]) -> list[str]:
    specs: list[str] = []
    project = data.get("project") or {}
    specs.extend(project.get("dependencies") or [])
    for group in (project.get("optional-dependencies") or {}).values():
        specs.extend(group)
    for group in (data.get("dependency-groups") or {}).values():
        specs.extend(s for s in group if isinstance(s, str))
    names = [n for n in (_pep508(s) for s in specs) if n]
    poetry = (data.get("tool") or {}).get("poetry") or {}
    names.extend(k for k in (poetry.get("dependencies") or {}) if k != "python")
    names.extend(poetry.get("dev-dependencies") or {})
    for group in (poetry.get("group") or {}).values():
        names.extend(group.get("dependencies") or {})
    return names


def _gomod_deps(text: str) -> list[str]:
    names: list[str] = []
    in_block = False
    for line in text.splitlines():
        s = line.split("//", 1)[0].strip()
        if s.startswith("require ("):
            in_block = True
        elif in_block and s == ")":
            in_block = False
        elif in_block and s:
            names.append(s.split()[0])
        elif s.startswith("require "):
            names.append(s.split()[1])
    return names


def pyproject_tools(text: str) -> set[str]:
    try:
        tool = tomllib.loads(text).get("tool")
    except (tomllib.TOMLDecodeError, RecursionError):  # deep nesting: treat as unreadable
        return set()
    return {str(k) for k in tool} if isinstance(tool, dict) else set()


# --- file patterns ------------------------------------------------------------------

_TEST_FILE = re.compile(
    r"(^test_.+\.py$|.+_test\.py$|.+\.(test|spec)\.[cm]?[jt]sx?$|.+_test\.go$"
    r"|.+Tests?\.cs$|.+Tests?\.java$|.+_spec\.rb$)"
)
_TEST_DIRS = frozenset({"tests", "test", "__tests__", "spec"})
_CODE_EXT = frozenset(
    ext
    for s in SKILLS.values()
    if s.category == "language" and s.id not in ("html", "css")
    for ext in s.extensions
)


def is_test_file(path: str) -> bool:
    p = PurePosixPath(path)
    if _TEST_FILE.match(p.name):
        return True
    return p.suffix in _CODE_EXT and any(part in _TEST_DIRS for part in p.parts[:-1])


def _name_matches(patterns: Iterable[str]) -> Callable[[str], bool]:
    regex = re.compile("|".join(f"(?:{p})" for p in patterns), re.IGNORECASE)
    return lambda path: bool(regex.fullmatch(PurePosixPath(path).name))


@dataclass(frozen=True)
class FileRule:
    skill: str
    match: Callable[[str], bool]
    describe: str
    kind: EvidenceKind = "file"
    root_only: bool = False


FILE_RULES: list[FileRule] = [
    FileRule(
        "ci",
        lambda p: bool(re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", p)),
        "GitHub Actions workflow",
        kind="workflow",
    ),
    FileRule(
        "ci",
        lambda p: p in (".gitlab-ci.yml", ".circleci/config.yml"),
        "CI pipeline config",
        kind="workflow",
    ),
    FileRule(
        "containers",
        _name_matches([r"Dockerfile(\..+)?", r".+\.dockerfile", r"(docker-)?compose\.ya?ml"]),
        "container build/compose file",
    ),
    FileRule("terraform", lambda p: p.endswith(".tf"), "Terraform configuration"),
    FileRule(
        "license",
        _name_matches([r"LICEN[CS]E(\..+)?", r"COPYING(\..+)?"]),
        "license file",
        root_only=True,
    ),
    FileRule(
        "static-typing",
        _name_matches([r"tsconfig(\..+)?\.json", r"\.?mypy\.ini", r"pyrightconfig\.json"]),
        "type-checker configuration",
    ),
    FileRule(
        "linting",
        _name_matches(
            [
                r"\.eslintrc(\..+)?",
                r"eslint\.config\.[cm]?[jt]s",
                r"\.?ruff\.toml",
                r"\.flake8",
                r"\.golangci\.ya?ml",
                r"biome\.jsonc?",
                r"\.prettierrc(\..+)?",
                r"\.rubocop\.yml",
                r"\.pre-commit-config\.yaml",
            ]
        ),
        "linter/formatter configuration",
    ),
    FileRule(
        "dependency-automation",
        lambda p: (
            p
            in (
                ".github/dependabot.yml",
                ".github/dependabot.yaml",
                "renovate.json",
                "renovate.json5",
                ".github/renovate.json",
            )
        ),
        "automated dependency updates config",
    ),
    FileRule(
        "e2e-testing",
        _name_matches(
            [r"playwright\.config\.[cm]?[jt]s", r"cypress\.config\.[cm]?[jt]s", r"cypress\.json"]
        ),
        "end-to-end test runner config",
    ),
    FileRule(
        "sql-databases",
        lambda p: (
            p.endswith(".sql")
            or p.endswith("schema.prisma")
            or bool(re.search(r"(^|/)(migrations|alembic/versions)/[^/]+\.(py|sql|ts|js)$", p))
        ),
        "SQL schema or migration",
    ),
    FileRule(
        "rest-api",
        _name_matches([r"openapi\.(ya?ml|json)", r"swagger\.(ya?ml|json)"]),
        "OpenAPI/Swagger API description",
    ),
    FileRule("graphql", lambda p: p.endswith((".graphql", ".gql")), "GraphQL schema/operation"),
    FileRule("nextjs", _name_matches([r"next\.config\.[cm]?[jt]s"]), "Next.js config"),
    FileRule("vue", lambda p: p.endswith(".vue"), "Vue single-file component"),
    FileRule("svelte", lambda p: p.endswith(".svelte"), "Svelte component"),
]


# --- detection ----------------------------------------------------------------------


def _pick(files: list[RepoFile]) -> RepoFile:
    return min(files, key=lambda f: (len(PurePosixPath(f.path).parts), f.path))


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def detect(snap: RepoSnapshot) -> list[Evidence]:
    """All evidence found in one repository snapshot."""
    files = [f for f in snap.files if not is_vendored(f.path)]
    out: list[Evidence] = []

    def add_files(
        skill: str, matched: list[RepoFile], what: str, kind: EvidenceKind = "file"
    ) -> None:
        if not matched:
            return
        rep = _pick(matched)
        more = f" (+{len(matched) - 1} more)" if len(matched) > 1 else ""
        out.append(
            Evidence(
                skill=skill,
                repo=snap.name,
                kind=kind,
                url=snap.blob_url(rep.path),
                path=rep.path,
                detail=f"{what}: {rep.path}{more}",
            )
        )

    # Languages: a real source file is direct evidence; linguist bytes alone are inferred.
    for skill in SKILLS.values():
        if skill.category != "language":
            continue
        matched = [f for f in files if PurePosixPath(f.path).suffix.lower() in skill.extensions]
        if matched:
            add_files(skill.id, matched, f"{_plural(len(matched), skill.name + ' file')}")
        else:
            nbytes = sum(snap.languages.get(n, 0) for n in skill.linguist)
            if nbytes:
                out.append(
                    Evidence(
                        skill=skill.id,
                        repo=snap.name,
                        kind="language-stats",
                        url=snap.html_url,
                        detail=f"GitHub language stats: {nbytes} bytes of {skill.name}",
                        inferred=True,
                        reason="GitHub reports this language, but no matching non-vendored file "
                        "was found in the fetched tree"
                        + (" (tree was truncated)" if snap.tree_truncated else ""),
                    )
                )

    # Tests.
    tests = [f for f in files if is_test_file(f.path)]
    add_files("testing", tests, _plural(len(tests), "test file"))

    # Simple path rules.
    for rule in FILE_RULES:
        matched = [
            f for f in files if rule.match(f.path) and (not rule.root_only or "/" not in f.path)
        ]
        add_files(rule.skill, matched, rule.describe, kind=rule.kind)

    # Documentation: a substantial README, or a docs site.
    readmes = [
        f
        for f in files
        if "/" not in f.path and re.fullmatch(r"readme(\..+)?", f.path, re.IGNORECASE)
    ]
    docs = [
        f
        for f in files
        if (f.path.startswith("docs/") and f.path.endswith((".md", ".rst")))
        or f.path in ("mkdocs.yml", "docs/conf.py")
    ]
    if readmes:
        r = max(readmes, key=lambda f: (f.size, f.path))  # README and README.md can coexist
        if r.size >= MIN_README_BYTES:
            out.append(
                Evidence(
                    skill="documentation",
                    repo=snap.name,
                    kind="file",
                    url=snap.blob_url(r.path),
                    path=r.path,
                    detail=f"README of {r.size} bytes",
                )
            )
        elif not docs:
            out.append(
                Evidence(
                    skill="documentation",
                    repo=snap.name,
                    kind="file",
                    url=snap.blob_url(r.path),
                    path=r.path,
                    detail=f"README of {r.size} bytes",
                    inferred=True,
                    reason=f"README exists but is under {MIN_README_BYTES} bytes",
                )
            )
    add_files("documentation", docs, "docs page")

    # Manifests: declared dependencies.
    for mpath, text in sorted(snap.manifests.items()):
        deps = {d.name: d for d in parse_manifest(mpath, text)}
        key_of = _pep503 if _is_python_manifest(mpath) else _norm
        for skill in SKILLS.values():
            for pkg in skill.packages:
                d = deps.get(key_of(pkg))
                if d:
                    out.append(
                        Evidence(
                            skill=skill.id,
                            repo=snap.name,
                            kind="dependency",
                            url=snap.blob_url(mpath, d.line),
                            path=mpath,
                            detail=f"declares `{pkg}` in {mpath}",
                        )
                    )
                    break
            for pkg in skill.inferred_from_packages:
                d = deps.get(key_of(pkg))
                if d:
                    out.append(
                        Evidence(
                            skill=skill.id,
                            repo=snap.name,
                            kind="dependency",
                            url=snap.blob_url(mpath, d.line),
                            path=mpath,
                            detail=f"declares `{pkg}` in {mpath}",
                            inferred=True,
                            reason=f"`{pkg}` is commonly used for {skill.name}, but the "
                            "dependency alone does not show the skill in use",
                        )
                    )
                    break
        if PurePosixPath(mpath).name == "pyproject.toml":
            tools = pyproject_tools(text)
            for tool, skill_id in (
                ("mypy", "static-typing"),
                ("pyright", "static-typing"),
                ("ruff", "linting"),
            ):
                if tool in tools:
                    line = _toml_table_line(text, f"tool.{tool}")
                    out.append(
                        Evidence(
                            skill=skill_id,
                            repo=snap.name,
                            kind="file",
                            url=snap.blob_url(mpath, line),
                            path=mpath,
                            detail=f"[tool.{tool}] configured in {mpath}",
                        )
                    )

    return _drop_shadowed(out)


def _drop_shadowed(evidence: list[Evidence]) -> list[Evidence]:
    """Within one repo, drop inferred evidence for a skill that has direct evidence."""
    direct = {(e.skill, e.repo) for e in evidence if not e.inferred}
    seen: set[tuple[str, str, str]] = set()
    result: list[Evidence] = []
    for e in evidence:
        if e.inferred and (e.skill, e.repo) in direct:
            continue
        key = (e.skill, e.repo, e.url)
        if key in seen:
            continue
        seen.add(key)
        result.append(e)
    return result
