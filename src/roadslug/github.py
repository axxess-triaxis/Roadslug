"""Minimal GitHub REST API client: pagination, rate limits, optional token.

All HTTP goes through a `Transport`, so tests can replay recorded responses
(`FixtureTransport`) and never touch the network.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import quote, urlencode

import httpx

API_ROOT = "https://api.github.com"
KEPT_HEADERS = ("link", "x-ratelimit-remaining", "x-ratelimit-reset", "retry-after")


class GitHubError(RuntimeError):
    """Raised for unexpected GitHub API responses."""


class RateLimitError(GitHubError):
    """Raised when the rate limit is exhausted and waiting is not allowed."""


class NotFoundError(GitHubError):
    """Raised on 404 (and 409 'Git Repository is empty')."""

    def __init__(self, message: str, status: int = 404) -> None:
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Response:
    status: int
    headers: Mapping[str, str]
    body: Any


class Transport(Protocol):
    def get(self, path: str, params: Mapping[str, str]) -> Response: ...


def request_key(path: str, params: Mapping[str, str]) -> str:
    """Stable textual key for a GET request (used for fixture file lookup)."""
    query = urlencode(sorted(params.items()))
    return f"GET {path}" + (f"?{query}" if query else "")


def fixture_filename(key: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", key.removeprefix("GET /")).strip("_")[:80]
    digest = hashlib.sha1(key.encode()).hexdigest()[:10]
    return f"{slug}__{digest}.json"


class HttpTransport:
    """Real network transport backed by httpx."""

    def __init__(
        self,
        token: str | None = None,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "roadslug-cli",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.Client(
            base_url=API_ROOT, headers=headers, timeout=timeout, transport=transport
        )

    def get(self, path: str, params: Mapping[str, str]) -> Response:
        try:
            r = self._client.get(path, params=dict(params))
        except httpx.HTTPError as exc:
            raise GitHubError(f"network error for {path}: {exc}") from exc
        try:
            body: Any = r.json()
        except ValueError:
            body = r.text
        headers = {k: r.headers[k] for k in KEPT_HEADERS if k in r.headers}
        return Response(r.status_code, headers, body)


@dataclass
class FixtureTransport:
    """Replays responses recorded by `RecordingTransport`. Never hits the network."""

    root: Path

    def get(self, path: str, params: Mapping[str, str]) -> Response:
        key = request_key(path, params)
        file = self.root / fixture_filename(key)
        if not file.exists():
            raise GitHubError(f"no recorded fixture for {key!r} (expected {file})")
        data = json.loads(file.read_text(encoding="utf-8"))
        return Response(data["status"], data["headers"], data["body"])


@dataclass
class RecordingTransport:
    """Wraps another transport and writes every response to `root`."""

    inner: Transport
    root: Path

    def get(self, path: str, params: Mapping[str, str]) -> Response:
        resp = self.inner.get(path, params)
        key = request_key(path, params)
        self.root.mkdir(parents=True, exist_ok=True)
        payload = {
            "request": key,
            "status": resp.status,
            "headers": dict(resp.headers),
            "body": resp.body,
        }
        text = json.dumps(payload, indent=1, sort_keys=True) + "\n"
        (self.root / fixture_filename(key)).write_text(text, encoding="utf-8", newline="\n")
        return resp


_LINK_NEXT = re.compile(r'<([^>]+)>;\s*rel="next"')


def next_page(link_header: str | None) -> int | None:
    """Return the page number of rel="next" in a Link header, if any."""
    if not link_header:
        return None
    m = _LINK_NEXT.search(link_header)
    if not m:
        return None
    pm = re.search(r"[?&]page=(\d+)", m.group(1))
    return int(pm.group(1)) if pm else None


@dataclass
class GitHubClient:
    transport: Transport
    max_wait_seconds: float = 60.0
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.time
    max_retries: int = 3
    requests_made: int = field(default=0, init=False)

    def _get(self, path: str, params: Mapping[str, str] | None = None) -> Response:
        params = dict(params or {})
        for attempt in range(self.max_retries + 1):
            resp = self.transport.get(path, params)
            self.requests_made += 1
            if resp.status in (403, 429) and self._is_rate_limited(resp):
                if attempt == self.max_retries:
                    break  # no request follows, so do not wait
                self._wait_for_reset(resp)
                continue
            if resp.status in (404, 409):
                raise NotFoundError(f"{resp.status} for {path}", status=resp.status)
            if resp.status >= 400:
                raise GitHubError(f"GitHub API {resp.status} for {path}: {_message(resp.body)}")
            return resp
        raise RateLimitError(f"still rate limited after {self.max_retries} retries: {path}")

    @staticmethod
    def _is_rate_limited(resp: Response) -> bool:
        h = resp.headers
        if "retry-after" in h or h.get("x-ratelimit-remaining") == "0":
            return True
        return "rate limit" in _message(resp.body).lower()

    def _wait_for_reset(self, resp: Response) -> None:
        h = resp.headers
        if "retry-after" in h:
            wait = self._retry_after_seconds(h["retry-after"])
        elif "x-ratelimit-reset" in h:
            wait = max(0.0, float(h["x-ratelimit-reset"]) - self.clock()) + 1
        else:
            wait = 60.0
        if wait > self.max_wait_seconds:
            raise RateLimitError(
                f"GitHub rate limit hit; reset in {int(wait)}s "
                f"(> --max-wait {int(self.max_wait_seconds)}s). "
                "Set GITHUB_TOKEN for a higher limit, or retry later."
            )
        self.sleep(wait)

    def paginate(self, path: str, params: Mapping[str, str] | None = None) -> Iterator[Any]:
        page = 1
        while True:
            p = {**(params or {}), "per_page": "100", "page": str(page)}
            resp = self._get(path, p)
            if not isinstance(resp.body, list):
                raise GitHubError(f"expected a list from {path}")
            yield from resp.body
            nxt = next_page(resp.headers.get("link"))
            if nxt is None or nxt <= page:
                return
            page = nxt

    # --- endpoints -----------------------------------------------------------------

    def list_repos(self, user: str) -> list[dict[str, Any]]:
        return list(self.paginate(f"/users/{quote(user)}/repos", {"type": "owner"}))

    def languages(self, owner: str, repo: str) -> dict[str, int]:
        body = self._get(f"/repos/{owner}/{repo}/languages").body
        return {str(k): int(v) for k, v in body.items()}

    def _retry_after_seconds(self, value: str) -> float:
        """Retry-After is either delta-seconds or an HTTP date; unknown means 60s."""
        try:
            return max(0.0, float(value))
        except ValueError:
            pass
        try:
            return max(0.0, parsedate_to_datetime(value).timestamp() - self.clock())
        except (TypeError, ValueError):
            return 60.0

    def is_empty(self, owner: str, repo: str) -> bool:
        """True only when GitHub says the repository has no commits (409)."""
        try:
            self._get(f"/repos/{owner}/{repo}/commits", {"per_page": "1"})
        except NotFoundError as exc:
            return exc.status == 409
        except RateLimitError:
            raise
        except GitHubError:
            return False  # the probe itself failed: emptiness is not proven
        return False

    def branch_head(self, owner: str, repo: str, branch: str) -> str:
        body = self._get(f"/repos/{owner}/{repo}/branches/{quote(branch, safe='')}").body
        return str(body["commit"]["sha"])

    def tree(self, owner: str, repo: str, sha: str) -> tuple[list[dict[str, Any]], bool]:
        body = self._get(f"/repos/{owner}/{repo}/git/trees/{sha}", {"recursive": "1"}).body
        return list(body.get("tree", [])), bool(body.get("truncated", False))

    def file_text(self, owner: str, repo: str, path: str, ref: str) -> str:
        body = self._get(f"/repos/{owner}/{repo}/contents/{quote(path)}", {"ref": ref}).body
        if not isinstance(body, dict) or body.get("encoding") != "base64":
            raise GitHubError(f"unexpected contents payload for {path}")
        return base64.b64decode(body["content"]).decode("utf-8", errors="replace")


def _message(body: Any) -> str:
    if isinstance(body, dict):
        return str(body.get("message", ""))
    return str(body)[:200]
