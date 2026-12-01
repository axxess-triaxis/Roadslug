"""Data models shared across the scanner, analyzer and report writers."""

from __future__ import annotations

from typing import Literal
from urllib.parse import quote

from pydantic import BaseModel, Field

EvidenceKind = Literal["file", "workflow", "dependency", "language-stats"]
Status = Literal["has", "inferred", "missing"]
Tier = Literal["required", "nice_to_have"]


class Evidence(BaseModel):
    """One concrete pointer that supports a skill claim.

    `inferred=False` means the URL itself shows the skill (a file, a workflow, a
    manifest line declaring the dependency). `inferred=True` means the skill is
    a reasonable guess from that URL, and `reason` says why it is only a guess.
    """

    skill: str
    repo: str
    kind: EvidenceKind
    url: str
    path: str | None = None
    detail: str
    inferred: bool = False
    reason: str | None = None


class RepoFile(BaseModel):
    path: str
    size: int = 0


class RepoSnapshot(BaseModel):
    """Everything the detectors need about one repository, fetched up front."""

    owner: str
    name: str
    html_url: str
    commit: str
    languages: dict[str, int] = Field(default_factory=dict)
    files: list[RepoFile] = Field(default_factory=list)
    manifests: dict[str, str] = Field(default_factory=dict)
    tree_truncated: bool = False

    def blob_url(self, path: str, line: int | None = None) -> str:
        url = f"{self.html_url}/blob/{self.commit}/{quote(path)}"
        return f"{url}#L{line}" if line else url

    def tree_url(self, path: str) -> str:
        return f"{self.html_url}/tree/{self.commit}/{quote(path)}"


class RepoSummary(BaseModel):
    name: str
    url: str
    commit: str | None = None
    languages: dict[str, int] = Field(default_factory=dict)
    tree_truncated: bool = False
    skipped: str | None = None


class Project(BaseModel):
    title: str
    pitch: str
    acceptance_criteria: list[str]
    proof: str


class RequirementResult(BaseModel):
    id: str
    label: str
    tier: Tier
    weight: float
    skills: list[str]
    status: Status
    credit: float
    matched_skills: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    evidence_total: int = 0
    projects: list[Project] = Field(default_factory=list)


class Coverage(BaseModel):
    score: float
    required_score: float
    formula: str
    worked: str
    required_worked: str
    credit: dict[str, float]


class GapReport(BaseModel):
    schema_version: int = 1
    user: str
    role: str
    role_file: str
    generated_at: str
    source: str
    repos: list[RepoSummary]
    coverage: Coverage
    requirements: list[RequirementResult]
    limitations: list[str]
