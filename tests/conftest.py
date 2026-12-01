"""Shared test setup. Network access is blocked for every test."""

from __future__ import annotations

import socket
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.fakegh import build_fixture_dev

ROOT = Path(__file__).resolve().parents[1]
OCTOCAT_FIXTURES = ROOT / "tests" / "fixtures" / "github" / "octocat"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    def guard(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("network access is disabled in tests")

    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket, "create_connection", guard)
    yield


@pytest.fixture
def fixture_dev(tmp_path: Path) -> Path:
    """A synthetic GitHub user, written in the recorded-fixture format."""
    return build_fixture_dev(tmp_path / "fixture-dev")
