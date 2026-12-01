from __future__ import annotations

from pathlib import Path

import pytest

from roadslug.roles import RoleError, load_role
from tests.conftest import ROOT

SAMPLE_ROLES = sorted((ROOT / "roles").glob("*.yml"))


def test_two_sample_roles_ship() -> None:
    assert {p.name for p in SAMPLE_ROLES} >= {"backend-engineer.yml", "fullstack-ts.yml"}


@pytest.mark.parametrize("path", SAMPLE_ROLES, ids=lambda p: p.name)
def test_sample_roles_load(path: Path) -> None:
    role = load_role(path)
    assert role.required
    assert role.nice_to_have
    assert all(r.weight > 0 for r in role.required + role.nice_to_have)


def write(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "role.yml"
    p.write_text(text, encoding="utf-8")
    return p


def test_unknown_skill_is_rejected(tmp_path: Path) -> None:
    p = write(tmp_path, "name: X\nrequired:\n  - skill: pythn\n")
    with pytest.raises(RoleError, match="pythn"):
        load_role(p)


def test_requirement_needs_exactly_one_of_skill_or_any_of(tmp_path: Path) -> None:
    p = write(tmp_path, "name: X\nrequired:\n  - skill: python\n    any_of: [go]\n")
    with pytest.raises(RoleError, match="exactly one"):
        load_role(p)


def test_non_positive_weight_is_rejected(tmp_path: Path) -> None:
    p = write(tmp_path, "name: X\nrequired:\n  - skill: python\n    weight: 0\n")
    with pytest.raises(RoleError, match="weight"):
        load_role(p)


def test_missing_file_and_bad_yaml(tmp_path: Path) -> None:
    with pytest.raises(RoleError, match="not found"):
        load_role(tmp_path / "nope.yml")
    with pytest.raises(RoleError, match="invalid YAML"):
        load_role(write(tmp_path, "name: [unclosed\n"))


def test_any_of_display_and_id(tmp_path: Path) -> None:
    role = load_role(write(tmp_path, "name: X\nrequired:\n  - any_of: [go, rust]\n"))
    req = role.required[0]
    assert req.id == "any:go|rust"
    assert req.display == "One of: Go, Rust"
    assert req.skills == ["go", "rust"]
