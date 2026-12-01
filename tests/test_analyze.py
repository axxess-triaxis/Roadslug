from __future__ import annotations

import pytest

from roadslug.analyze import build_report, evaluate
from roadslug.models import Evidence, RepoFile, RepoSnapshot
from roadslug.projects import MAX_PROJECTS, MIN_PROJECTS, projects_for, projects_for_skill
from roadslug.roles import Requirement, Role
from roadslug.skills import SKILLS


def ev(skill: str, inferred: bool = False) -> Evidence:
    return Evidence(
        skill=skill,
        repo="r",
        kind="file",
        url=f"https://github.com/u/r/blob/x/{skill}",
        detail=skill,
        inferred=inferred,
        reason="because" if inferred else None,
    )


def test_status_has_inferred_missing() -> None:
    by_skill = {"python": [ev("python")], "rest-api": [ev("rest-api", inferred=True)]}
    assert evaluate(Requirement(skill="python"), "required", by_skill).status == "has"
    assert evaluate(Requirement(skill="rest-api"), "required", by_skill).status == "inferred"
    assert evaluate(Requirement(skill="ci"), "required", by_skill).status == "missing"


def test_any_of_takes_best_option_and_names_it() -> None:
    by_skill = {"go": [ev("go", inferred=True)], "rust": [ev("rust")]}
    r = evaluate(Requirement(any_of=["python", "go", "rust"]), "required", by_skill)
    assert r.status == "has"
    assert r.matched_skills == ["rust"]
    assert [e.skill for e in r.evidence] == ["rust"]


def test_has_gets_no_projects_gaps_get_three_to_five() -> None:
    by_skill = {"python": [ev("python")], "rest-api": [ev("rest-api", inferred=True)]}
    assert evaluate(Requirement(skill="python"), "required", by_skill).projects == []
    for skill in ("rest-api", "ci"):
        n = len(evaluate(Requirement(skill=skill), "required", by_skill).projects)
        assert MIN_PROJECTS <= n <= MAX_PROJECTS


@pytest.mark.parametrize("skill_id", sorted(SKILLS))
def test_every_skill_has_three_to_five_projects_with_criteria(skill_id: str) -> None:
    projects = projects_for_skill(skill_id)
    assert MIN_PROJECTS <= len(projects) <= MAX_PROJECTS
    for p in projects:
        assert len(p.acceptance_criteria) >= 3
        assert p.proof
        assert "{" not in p.title + p.pitch + p.proof + "".join(p.acceptance_criteria)


def test_any_of_projects_rotate_options_and_ideas_and_cap_at_five() -> None:
    projects = projects_for(["fastapi", "express", "gin"])
    assert len(projects) == MAX_PROJECTS
    assert [p.title for p in projects[:3]] == [
        "FastAPI CRUD service",
        "Express service with persistence",
        "Gin auth and background jobs",
    ]


def test_coverage_formula_and_worked_example() -> None:
    role = Role(
        name="T",
        required=[Requirement(skill="python", weight=3), Requirement(skill="rest-api", weight=2)],
        nice_to_have=[Requirement(skill="ci", weight=1)],
    )
    snap = RepoSnapshot(
        owner="u",
        name="r",
        html_url="https://github.com/u/r",
        commit="d" * 40,
        files=[RepoFile(path="app.py", size=10), RepoFile(path="requirements.txt", size=10)],
        manifests={"requirements.txt": "flask\n"},
    )
    report = build_report(
        user="u",
        role=role,
        role_file="roles/t.yml",
        snapshots=[snap],
        summaries=[],
        notes=["a note"],
        generated_at="2026-01-01T00:00:00+00:00",
        source="test",
    )
    # python has (3*1), rest-api inferred from flask (2*0.5), ci missing (1*0)
    assert report.coverage.score == pytest.approx(100 * 4 / 6, abs=0.05)
    assert report.coverage.required_score == pytest.approx(100 * 4 / 5, abs=0.05)
    assert report.coverage.worked == "100 * (3*1 + 2*0.5 + 1*0) / 6 = 100 * 4 / 6 = 66.7"
    assert "credit is has = 1.0, inferred = 0.5, missing = 0.0" in report.coverage.formula
    assert "a note" in report.limitations


def test_every_template_renders_for_every_category() -> None:
    from roadslug.projects import _catalog, _fill

    values = {"name": "X", "lang": "L", "manifest": "M", "test": "T"}
    for category, templates in _catalog()["templates"].items():
        assert MIN_PROJECTS <= len(templates) <= MAX_PROJECTS, category
        for raw in templates:
            p = _fill(raw, values)
            assert len(p.acceptance_criteria) >= 3
