"""Compare detected evidence with a role profile and score the coverage."""

from __future__ import annotations

from collections import defaultdict

from roadslug.detect import detect
from roadslug.models import (
    Coverage,
    Evidence,
    GapReport,
    RepoSnapshot,
    RepoSummary,
    RequirementResult,
    Status,
    Tier,
)
from roadslug.projects import projects_for
from roadslug.roles import Requirement, Role

CREDIT: dict[Status, float] = {"has": 1.0, "inferred": 0.5, "missing": 0.0}
MAX_EVIDENCE_PER_REQUIREMENT = 10
FORMULA = (
    "coverage = 100 * sum(weight * credit) / sum(weight), over every requirement; "
    "credit is has = 1.0, inferred = 0.5, missing = 0.0. "
    "required coverage uses the same formula over required items only."
)
LIMITATIONS = [
    "Only public repositories owned by the user are read; private work, forks (by default), "
    "and contributions to other people's repos are not counted.",
    "Detection is static: files, manifests and workflows are matched by name and content; "
    "code is not executed and code quality is not judged.",
    "A missing skill means no public evidence was found, not that the person lacks the skill.",
    "Evidence links are permalinks to the commit that was analysed.",
]


def collect_evidence(snapshots: list[RepoSnapshot]) -> dict[str, list[Evidence]]:
    by_skill: dict[str, list[Evidence]] = defaultdict(list)
    for snap in snapshots:
        for ev in detect(snap):
            by_skill[ev.skill].append(ev)
    return by_skill


def skill_status(evidence: list[Evidence]) -> Status:
    if any(not e.inferred for e in evidence):
        return "has"
    return "inferred" if evidence else "missing"


def _rank(e: Evidence) -> tuple[int, str, str]:
    return (1 if e.inferred else 0, e.repo.lower(), e.url)


def evaluate(
    req: Requirement, tier: Tier, by_skill: dict[str, list[Evidence]]
) -> RequirementResult:
    statuses = {s: skill_status(by_skill.get(s, [])) for s in req.skills}
    best: Status = max(statuses.values(), key=lambda st: CREDIT[st])
    matched = [s for s, st in statuses.items() if st == best and st != "missing"]
    evidence = sorted((e for s in matched for e in by_skill.get(s, [])), key=_rank)
    if best == "has":
        evidence = [e for e in evidence if not e.inferred] + [e for e in evidence if e.inferred]
    return RequirementResult(
        id=req.id,
        label=req.display,
        tier=tier,
        weight=req.weight,
        skills=req.skills,
        status=best,
        credit=CREDIT[best],
        matched_skills=matched,
        evidence=evidence[:MAX_EVIDENCE_PER_REQUIREMENT],
        evidence_total=len(evidence),
        projects=[] if best == "has" else projects_for(req.skills),
    )


def _score(items: list[RequirementResult]) -> tuple[float, str]:
    total_w = sum(r.weight for r in items)
    earned = sum(r.weight * r.credit for r in items)
    score = round(100 * earned / total_w, 1) if total_w else 0.0
    terms = " + ".join(f"{_n(r.weight)}*{_n(r.credit)}" for r in items)
    worked = f"100 * ({terms}) / {_n(total_w)} = 100 * {_n(earned)} / {_n(total_w)} = {score}"
    return score, worked


def _n(x: float) -> str:
    return f"{x:g}"


def build_report(
    *,
    user: str,
    role: Role,
    role_file: str,
    snapshots: list[RepoSnapshot],
    summaries: list[RepoSummary],
    notes: list[str],
    generated_at: str,
    source: str,
) -> GapReport:
    by_skill = collect_evidence(snapshots)
    results = [evaluate(r, "required", by_skill) for r in role.required]
    results += [evaluate(r, "nice_to_have", by_skill) for r in role.nice_to_have]
    score, worked = _score(results)
    req_score, req_worked = _score([r for r in results if r.tier == "required"])
    return GapReport(
        user=user,
        role=role.name,
        role_file=role_file,
        generated_at=generated_at,
        source=source,
        repos=summaries,
        coverage=Coverage(
            score=score,
            required_score=req_score,
            formula=FORMULA,
            worked=worked,
            required_worked=req_worked,
            credit=dict(CREDIT),
        ),
        requirements=results,
        limitations=[*LIMITATIONS, *notes],
    )
