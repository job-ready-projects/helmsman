"""Typed run configuration, loaded from helmsman.yaml."""

from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field

REPO_ROOT = Path(__file__).resolve().parents[2]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Provider(_Strict):
    base_url: str
    api_key_env: str


class ModelChoice(_Strict):
    provider: str
    model: str
    max_tokens: int = Field(default=4000, gt=0)
    usd_per_mtok: tuple[float, float] = (0.0, 0.0)


class RoleModel(ModelChoice):
    fallbacks: list[ModelChoice] = Field(default_factory=list)


class Budgets(_Strict):
    max_agent_steps: int = Field(gt=0)
    max_tokens: int = Field(gt=0)
    max_wall_seconds: int = Field(gt=0)
    max_test_loops: int = Field(ge=1)
    max_usd: float = Field(ge=0)


class Policy(_Strict):
    writable: list[str]
    denied: list[str]
    commands: list[list[str]]
    command_timeout_seconds: int = Field(default=300, gt=0)


class Target(_Strict):
    repo_url: str
    base_branch: str = "main"
    setup: dict[str, list[str]] = Field(default_factory=dict)
    tests: dict[str, list[list[str]]]  # service -> CI check commands


class HelmsmanConfig(_Strict):
    providers: dict[str, Provider]
    models: dict[str, RoleModel]
    budgets: Budgets
    policy: Policy
    target: Target

    @classmethod
    def load(cls, path: Path = REPO_ROOT / "helmsman.yaml") -> Self:
        return cls.model_validate(yaml.safe_load(path.read_text()))

    def role(self, name: str) -> RoleModel:
        if name not in self.models:
            raise KeyError(f"no model configured for role {name!r}")
        return self.models[name]
