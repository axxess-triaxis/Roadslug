"""Roadslug command-line interface."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import typer

from roadslug import __version__
from roadslug.analyze import build_report
from roadslug.github import (
    FixtureTransport,
    GitHubClient,
    GitHubError,
    HttpTransport,
    RecordingTransport,
    Transport,
)
from roadslug.report import write_reports
from roadslug.roles import RoleError, load_role
from roadslug.scan import scan_user

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Evidence-driven developer skills gap analysis and build-to-proof projects.",
)


@app.callback()
def main() -> None:
    """Roadslug CLI."""


@app.command()
def version() -> None:
    """Print the Roadslug version."""
    typer.echo(__version__)


@app.command()
def analyze(
    user: Annotated[str, typer.Argument(help="GitHub username to analyse.")],
    role: Annotated[Path, typer.Option("--role", "-r", help="Role profile YAML.")],
    out: Annotated[Path, typer.Option("--out", "-o", help="Output directory.")] = Path("reports"),
    fixtures: Annotated[
        Path | None,
        typer.Option(help="Replay recorded API responses from this directory (offline)."),
    ] = None,
    record: Annotated[
        Path | None,
        typer.Option(help="Record every API response into this directory."),
    ] = None,
    include_forks: Annotated[bool, typer.Option(help="Also analyse forked repos.")] = False,
    max_repos: Annotated[
        int | None, typer.Option(min=1, help="Analyse at most this many repos.")
    ] = None,
    max_wait: Annotated[
        float, typer.Option(help="Longest wait (seconds) for a rate-limit reset.")
    ] = 60.0,
    generated_at: Annotated[
        str | None, typer.Option(hidden=True, help="Override the timestamp (for examples).")
    ] = None,
) -> None:
    """Analyse USER's public repos against a role profile and write a gap report."""
    try:
        role_profile = load_role(role)
    except RoleError as exc:
        typer.secho(str(exc), err=True, fg=typer.colors.RED)
        raise typer.Exit(2) from None

    transport: Transport
    if fixtures is not None:
        transport = FixtureTransport(fixtures)
        source = f"recorded GitHub API fixtures ({fixtures.as_posix()})"
    else:
        token = os.environ.get("GITHUB_TOKEN") or None
        transport = HttpTransport(token=token)
        source = "GitHub REST API" + (" (authenticated)" if token else " (unauthenticated)")
    if record is not None:
        transport = RecordingTransport(transport, record)

    client = GitHubClient(transport, max_wait_seconds=max_wait)
    try:
        scan = scan_user(
            client,
            user,
            include_forks=include_forks,
            max_repos=max_repos,
            progress=lambda m: typer.echo(m, err=True),
        )
    except GitHubError as exc:
        typer.secho(f"GitHub error: {exc}", err=True, fg=typer.colors.RED)
        raise typer.Exit(1) from None

    report = build_report(
        user=user,
        role=role_profile,
        role_file=role.as_posix(),
        snapshots=scan.snapshots,
        summaries=scan.summaries,
        notes=scan.notes,
        generated_at=generated_at or datetime.now(UTC).replace(microsecond=0).isoformat(),
        source=source,
    )
    md, js = write_reports(report, out, role.stem)
    c = report.coverage
    typer.echo(
        f"coverage {c.score:g}% (required {c.required_score:g}%) "
        f"from {len(scan.snapshots)} repos, {client.requests_made} API requests"
    )
    typer.echo(f"wrote {md.as_posix()}")
    typer.echo(f"wrote {js.as_posix()}")
