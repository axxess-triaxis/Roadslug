"""Role profiles: YAML files listing required and nice-to-have skills with weights."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from roadslug.skills import SKILLS


class RoleError(ValueError):
    """Raised when a role file is missing or malformed."""


class Requirement(BaseModel):
    """Either one `skill`, or `any_of` several skills (best match counts)."""

    model_config = ConfigDict(extra="forbid")  # a typo like `weigth` must not be ignored

    skill: str | None = None
    any_of: list[str] | None = None
    label: str | None = None
    weight: float = Field(default=1.0, gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if (self.skill is None) == (self.any_of is None):
            raise ValueError("each requirement needs exactly one of `skill` or `any_of`")
        if not self.skills or not all(self.skills):
            raise ValueError("`skill` must be non-empty and `any_of` must list at least one skill")
        unknown = [s for s in self.skills if s not in SKILLS]
        if unknown:
            raise ValueError(f"unknown skill id(s) {unknown}; known: {sorted(SKILLS)}")
        return self

    @property
    def skills(self) -> list[str]:
        return [self.skill] if self.skill else list(self.any_of or [])

    @property
    def id(self) -> str:
        return self.skill or "any:" + "|".join(self.any_of or [])

    @property
    def display(self) -> str:
        if self.label:
            return self.label
        names = [SKILLS[s].name for s in self.skills]
        return names[0] if len(names) == 1 else "One of: " + ", ".join(names)


class Role(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str = ""
    required: list[Requirement]
    nice_to_have: list[Requirement] = Field(default_factory=list)


class _UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that rejects duplicate mapping keys instead of keeping the last."""


def _unique_mapping(loader: yaml.SafeLoader, node: yaml.MappingNode) -> dict[Any, Any]:
    seen: set[Any] = set()
    for key_node, _value in node.value:
        key = loader.construct_object(key_node)
        try:
            hash(key)
        except TypeError:
            raise yaml.constructor.ConstructorError(
                None, None, f"unsupported mapping key {key!r}", key_node.start_mark
            ) from None
        if key in seen:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate key {key!r}", key_node.start_mark
            )
        seen.add(key)
    return loader.construct_mapping(node)


_UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


def load_role(path: Path) -> Role:
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_UniqueKeyLoader)
    except FileNotFoundError:
        raise RoleError(f"role file not found: {path}") from None
    except UnicodeDecodeError as exc:
        raise RoleError(f"{path}: not valid UTF-8 ({exc.reason} at byte {exc.start})") from None
    except OSError as exc:
        raise RoleError(f"{path}: cannot read role file ({exc.strerror})") from None
    except yaml.YAMLError as exc:
        raise RoleError(f"{path}: invalid YAML: {exc}") from None
    try:
        return Role.model_validate(data)
    except ValidationError as exc:
        raise RoleError(f"{path}: invalid role profile:\n{exc}") from None
