from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from roadslug.github import (
    FixtureTransport,
    GitHubClient,
    GitHubError,
    NotFoundError,
    RateLimitError,
    RecordingTransport,
    Response,
    next_page,
)


@dataclass
class ScriptedTransport:
    """Returns queued responses in order and records every request."""

    responses: list[Response]
    calls: list[tuple[str, dict[str, str]]] = field(default_factory=list)

    def get(self, path: str, params: Mapping[str, str]) -> Response:
        self.calls.append((path, dict(params)))
        return self.responses.pop(0)


def ok(body: object, **headers: str) -> Response:
    return Response(200, headers, body)


def test_next_page_parses_link_header() -> None:
    link = (
        '<https://api.github.com/users/x/repos?page=2&per_page=100>; rel="next", '
        '<https://api.github.com/users/x/repos?page=5&per_page=100>; rel="last"'
    )
    assert next_page(link) == 2
    assert next_page('<https://api.github.com/x?page=1>; rel="prev"') is None
    assert next_page(None) is None


def test_paginate_follows_link_until_last_page() -> None:
    t = ScriptedTransport(
        [
            ok([{"name": "a"}], link='<https://api.github.com/u?page=2>; rel="next"'),
            ok([{"name": "b"}], link='<https://api.github.com/u?page=3>; rel="next"'),
            ok([{"name": "c"}]),
        ]
    )
    repos = GitHubClient(t).list_repos("someone")
    assert [r["name"] for r in repos] == ["a", "b", "c"]
    assert [c[1]["page"] for c in t.calls] == ["1", "2", "3"]
    assert all(c[1]["per_page"] == "100" for c in t.calls)


def test_rate_limit_waits_for_reset_then_retries() -> None:
    slept: list[float] = []
    t = ScriptedTransport(
        [
            Response(
                403,
                {"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1010"},
                {"message": "API rate limit exceeded"},
            ),
            ok({"Python": 10}),
        ]
    )
    client = GitHubClient(t, sleep=slept.append, clock=lambda: 1000.0)
    assert client.languages("o", "r") == {"Python": 10}
    assert slept == [11.0]
    assert client.requests_made == 2


def test_secondary_rate_limit_uses_retry_after() -> None:
    slept: list[float] = []
    t = ScriptedTransport([Response(429, {"retry-after": "3"}, {}), ok({})])
    GitHubClient(t, sleep=slept.append).languages("o", "r")
    assert slept == [3.0]


def test_rate_limit_longer_than_max_wait_fails_with_hint() -> None:
    t = ScriptedTransport(
        [Response(403, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": "5000"}, {})]
    )
    client = GitHubClient(t, max_wait_seconds=60, sleep=lambda _s: None, clock=lambda: 1000.0)
    with pytest.raises(RateLimitError, match="GITHUB_TOKEN"):
        client.languages("o", "r")


def test_gives_up_after_max_retries() -> None:
    limited = Response(429, {"retry-after": "1"}, {})
    t = ScriptedTransport([limited] * 4)
    with pytest.raises(RateLimitError, match="after 3 retries"):
        GitHubClient(t, sleep=lambda _s: None).languages("o", "r")


def test_plain_403_is_not_treated_as_rate_limit() -> None:
    t = ScriptedTransport(
        [Response(403, {"x-ratelimit-remaining": "40"}, {"message": "Resource not accessible"})]
    )
    with pytest.raises(GitHubError, match="403"):
        GitHubClient(t).languages("o", "r")


@pytest.mark.parametrize("status", [404, 409])
def test_404_and_409_raise_not_found(status: int) -> None:
    t = ScriptedTransport([Response(status, {}, {"message": "nope"})])
    with pytest.raises(NotFoundError):
        GitHubClient(t).branch_head("o", "r", "main")


def test_recording_then_replaying_round_trips(tmp_path: Path) -> None:
    inner = ScriptedTransport([ok([{"name": "a"}])])
    GitHubClient(RecordingTransport(inner, tmp_path)).list_repos("u")
    replayed = GitHubClient(FixtureTransport(tmp_path)).list_repos("u")
    assert replayed == [{"name": "a"}]


def test_fixture_transport_reports_missing_recording(tmp_path: Path) -> None:
    with pytest.raises(GitHubError, match="no recorded fixture"):
        GitHubClient(FixtureTransport(tmp_path)).list_repos("ghost")
