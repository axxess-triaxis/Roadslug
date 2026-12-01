"""Fetch a user's public repositories into RepoSnapshots."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from roadslug.detect import is_manifest
from roadslug.github import GitHubClient, GitHubError, NotFoundError, RateLimitError
from roadslug.models import RepoFile, RepoSnapshot, RepoSummary

MAX_MANIFESTS_PER_REPO = 8


@dataclass
class ScanResult:
    snapshots: list[RepoSnapshot] = field(default_factory=list)
    summaries: list[RepoSummary] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def scan_user(
    client: GitHubClient,
    user: str,
    *,
    include_forks: bool = False,
    max_repos: int | None = None,
    progress: Callable[[str], None] = lambda _msg: None,
) -> ScanResult:
    result = ScanResult()
    repos = sorted(client.list_repos(user), key=lambda r: str(r["name"]).lower())
    picked: list[dict[str, Any]] = []
    for repo in repos:
        summary = RepoSummary(name=repo["name"], url=repo["html_url"])
        if repo.get("fork") and not include_forks:
            summary.skipped = "fork (forked code is not the user's own work; use --include-forks)"
        else:
            picked.append(repo)
            continue
        result.summaries.append(summary)

    for repo in picked:
        # Count only repos that produced a snapshot, so empty or unreadable
        # repos do not use up --max-repos slots.
        if max_repos is not None and len(result.snapshots) >= max_repos:
            result.summaries.append(
                RepoSummary(
                    name=repo["name"],
                    url=repo["html_url"],
                    skipped=f"over --max-repos {max_repos}",
                )
            )
            continue
        progress(f"scanning {repo['full_name']}")
        try:
            snap = scan_repo(client, repo, result.notes)
        except RateLimitError:
            raise  # stop the run with the GITHUB_TOKEN hint, never a partial report
        except GitHubError as exc:
            # `size` is recomputed hourly, and a 404 or 409 from the branch, tree or
            # languages endpoints does not prove emptiness on its own. Only the commit
            # list decides: an empty repository answers 409 there.
            empty = isinstance(exc, NotFoundError) and client.is_empty(
                repo["owner"]["login"], repo["name"]
            )
            reason = "empty repository" if empty else f"not readable ({exc})"
            result.summaries.append(
                RepoSummary(name=repo["name"], url=repo["html_url"], skipped=reason)
            )
            continue
        result.snapshots.append(snap)
        result.summaries.append(
            RepoSummary(
                name=snap.name,
                url=snap.html_url,
                commit=snap.commit,
                languages=snap.languages,
                tree_truncated=snap.tree_truncated,
            )
        )
    result.summaries.sort(key=lambda s: s.name.lower())
    return result


def scan_repo(client: GitHubClient, repo: dict[str, Any], notes: list[str]) -> RepoSnapshot:
    owner = repo["owner"]["login"]
    name = repo["name"]
    commit = client.branch_head(owner, name, repo["default_branch"])
    entries, truncated = client.tree(owner, name, commit)
    files = [
        RepoFile(path=e["path"], size=int(e.get("size") or 0))
        for e in entries
        if e.get("type") == "blob"
    ]
    if truncated:
        notes.append(f"{name}: GitHub truncated the file tree; some evidence may be missing.")
    languages = client.languages(owner, name)

    manifests: dict[str, str] = {}
    candidates = sorted(
        (f.path for f in files if is_manifest(f.path)), key=lambda p: (p.count("/"), p)
    )
    if len(candidates) > MAX_MANIFESTS_PER_REPO:
        notes.append(f"{name}: read {MAX_MANIFESTS_PER_REPO} of {len(candidates)} manifests.")
    for path in candidates[:MAX_MANIFESTS_PER_REPO]:
        try:
            manifests[path] = client.file_text(owner, name, path, commit)
        except RateLimitError:
            raise
        except GitHubError as exc:
            notes.append(f"{name}: could not read {path} ({exc}).")
    return RepoSnapshot(
        owner=owner,
        name=name,
        html_url=repo["html_url"],
        commit=commit,
        languages=languages,
        files=files,
        manifests=manifests,
        tree_truncated=truncated,
    )
