"""Build-to-proof project suggestions for each gap."""

from __future__ import annotations

from functools import cache
from importlib import resources
from itertools import chain, zip_longest
from typing import Any

import yaml

from roadslug.models import Project
from roadslug.skills import SKILLS

MIN_PROJECTS = 3
MAX_PROJECTS = 5
_DEFAULTS = {
    "lang": "your main language",
    "manifest": "a project manifest",
    "test": "the ecosystem's standard test runner",
}


@cache
def _catalog() -> dict[str, Any]:
    text = resources.files("roadslug").joinpath("data/projects.yml").read_text(encoding="utf-8")
    data: dict[str, Any] = yaml.safe_load(text)
    return data


def _fill(raw: dict[str, Any], values: dict[str, str]) -> Project:
    def f(s: str) -> str:
        return s.format(**values)

    return Project(
        title=f(raw["title"]),
        pitch=f(raw["pitch"]),
        acceptance_criteria=[f(c) for c in raw["acceptance_criteria"]],
        proof=f(raw["proof"]),
    )


def projects_for_skill(skill_id: str) -> list[Project]:
    skill = SKILLS[skill_id]
    catalog = _catalog()
    values = {**_DEFAULTS, **skill.ecosystem, "name": skill.name}
    specific = catalog["skills"].get(skill_id)
    if specific:
        return [_fill(p, values) for p in specific]
    templates = catalog["templates"].get(skill.category) or catalog["templates"]["generic"]
    return [_fill(p, values) for p in templates]


def projects_for(skill_ids: list[str]) -> list[Project]:
    """3-5 projects. For an any-of requirement, rotate through both the options and
    their project ideas, so the list varies in skill *and* in kind of project."""
    per_skill = [projects_for_skill(s) for s in skill_ids]
    if len(per_skill) == 1:
        return per_skill[0][:MAX_PROJECTS]
    rotated = [
        per_skill[k % len(per_skill)][k % len(per_skill[k % len(per_skill)])]
        for k in range(MAX_PROJECTS * len(per_skill))
    ]
    fallback = [p for p in chain.from_iterable(zip_longest(*per_skill)) if p is not None]
    seen: set[str] = set()
    out: list[Project] = []
    for p in rotated + fallback:
        if p.title not in seen:
            seen.add(p.title)
            out.append(p)
    return out[:MAX_PROJECTS]
