"""Render a GapReport as Markdown and JSON."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from roadslug.models import Evidence, GapReport, RequirementResult

MAX_EVIDENCE_SHOWN = 5
STATUS_LABEL = {"has": "Has", "inferred": "Inferred", "missing": "Missing"}
TIER_LABEL = {"required": "required", "nice_to_have": "nice-to-have"}


def to_json(report: GapReport) -> str:
    return report.model_dump_json(indent=2) + "\n"


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _one_line(text: str) -> str:
    """Repository-controlled text (paths) may hold line breaks or other control
    characters; replace them so they cannot start new Markdown blocks."""
    return re.sub(r"[\x00-\x1f\x7f\x85\u2028\u2029]", "\ufffd", text)


def _md_text(text: str) -> str:
    """Escape Markdown syntax so repository-derived text (paths in notes) stays literal."""
    return re.sub(r"([\\`*_\[\]<>#|!~])", r"\\\1", text)


def _evidence_line(e: Evidence) -> str:
    where = f"`{e.repo}`"
    # Backslash first, so a path's own backslash cannot cancel the bracket escapes.
    text = _cell(_one_line(e.detail).replace("\\", "\\\\")).replace("[", r"\[").replace("]", r"\]")
    line = f"- [{text}]({e.url}) in {where}"
    if e.inferred:
        line += f" - *inferred: {e.reason}*"
    return line


def _evidence_block(r: RequirementResult) -> list[str]:
    lines = [_evidence_line(e) for e in r.evidence[:MAX_EVIDENCE_SHOWN]]
    hidden = r.evidence_total - min(len(r.evidence), MAX_EVIDENCE_SHOWN)
    if hidden > 0:
        lines.append(f"- ...and {hidden} more (see the JSON report)")
    return lines


def _heading(r: RequirementResult) -> str:
    return f"### {r.label} ({TIER_LABEL[r.tier]}, weight {r.weight:g})"


def to_markdown(report: GapReport) -> str:
    rs = report.requirements
    has = [r for r in rs if r.status == "has"]
    inferred = [r for r in rs if r.status == "inferred"]
    missing = [r for r in rs if r.status == "missing"]
    analysed = [s for s in report.repos if not s.skipped]
    skipped = [s for s in report.repos if s.skipped]
    c = report.coverage

    out: list[str] = [
        f"# Roadslug gap report: {report.user} vs {report.role}",
        "",
        f"- GitHub user: [{report.user}](https://github.com/{report.user})",
        f"- Role profile: `{report.role_file}`",
        f"- Source: {report.source}",
        f"- Generated: {report.generated_at}",
        f"- Repositories analysed: {len(analysed)} (skipped: {len(skipped)})",
        "",
        "## Coverage",
        "",
        f"**{c.score:g}%** of the role overall, **{c.required_score:g}%** of required skills.",
        "",
        f"Formula: {c.formula}",
        "",
        f"- Overall: `{c.worked}`",
        f"- Required only: `{c.required_worked}`",
        "",
        "| Requirement | Tier | Weight | Status | Evidence links |",
        "|---|---|---|---|---|",
    ]
    for r in rs:
        out.append(
            f"| {_cell(r.label)} | {TIER_LABEL[r.tier]} | {r.weight:g} | "
            f"{STATUS_LABEL[r.status]} | {r.evidence_total} |"
        )

    out += ["", f"## Has, with evidence ({len(has)})", ""]
    if not has:
        out += ["No requirement has direct evidence yet.", ""]
    for r in has:
        out += [_heading(r), "", *_evidence_block(r), ""]

    out += [
        f"## Inferred ({len(inferred)})",
        "",
        "Inferred skills have a pointer, but the pointer alone does not prove the skill. "
        "They earn half credit until a build-to-proof project turns them into direct "
        "evidence.",
        "",
    ]
    if not inferred:
        out += ["None.", ""]
    for r in inferred:
        out += [_heading(r), "", *_evidence_block(r), ""]

    out += [f"## Missing ({len(missing)})", ""]
    if not missing:
        out += ["None.", ""]
    for r in missing:
        out.append(
            f"- **{r.label}** ({TIER_LABEL[r.tier]}, weight {r.weight:g}): "
            "no public evidence found."
        )
    out.append("")

    gaps = inferred + missing
    gaps.sort(key=lambda r: (r.tier != "required", -r.weight, r.label))
    out += [
        "## Build-to-proof projects",
        "",
        "Each gap gets 3-5 small projects. Finishing one should leave evidence that "
        "Roadslug detects on the next run (see *Proof*).",
        "",
    ]
    if not gaps:
        out += ["No gaps: every requirement has direct evidence.", ""]
    for r in gaps:
        out += [
            f"### {r.label} ({STATUS_LABEL[r.status].lower()}, "
            f"{TIER_LABEL[r.tier]}, weight {r.weight:g})",
            "",
        ]
        for i, p in enumerate(r.projects, start=1):
            out += [f"{i}. **{p.title}** - {p.pitch}", "", "   Acceptance criteria:", ""]
            out += [f"   - [ ] {ac}" for ac in p.acceptance_criteria]
            out += ["", f"   Proof: {p.proof}", ""]

    out += ["## Repositories", "", "| Repository | Commit analysed | Notes |", "|---|---|---|"]
    for s in report.repos:
        commit = f"[`{s.commit[:7]}`]({s.url}/tree/{s.commit})" if s.commit else "-"
        note = (
            f"skipped: {s.skipped}"
            if s.skipped
            else ("file tree truncated by GitHub" if s.tree_truncated else "")
        )
        out.append(f"| [{s.name}]({s.url}) | {commit} | {_cell(note)} |")

    out += ["", "## Limitations", ""]
    out += [f"- {_md_text(_one_line(x))}" for x in report.limitations]
    out.append("")
    return "\n".join(out)


def _safe(text: str) -> str:
    """Filesystem-safe name that keeps `_`, `-` and `.` so distinct inputs stay distinct."""
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-")


def write_reports(report: GapReport, out_dir: Path, role_stem: str) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Lowercase so names stay distinct on case-insensitive filesystems (Windows, macOS).
    stem = _safe(role_stem).lower()
    if stem != role_stem:
        # Sanitising or lowercasing lost information, so stems could collide: add a
        # digest. `~` never survives _safe(), so it cannot equal any safe stem.
        digest = hashlib.sha256(role_stem.encode("utf-8")).hexdigest()[:8]
        stem = f"{stem}~{digest}"
    base = out_dir / f"{_safe(report.user.lower())}--{stem}"
    # Append, never with_suffix(): a dotted role stem (backend.v1) must survive.
    md, js = base.with_name(base.name + ".md"), base.with_name(base.name + ".json")
    md.write_text(to_markdown(report), encoding="utf-8", newline="\n")
    js.write_text(to_json(report), encoding="utf-8", newline="\n")
    return md, js
