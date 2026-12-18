"""Typed records for Fairway-Bench. Everything read from disk is validated here."""

from datetime import datetime
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

Sha = Field(pattern=r"^[0-9a-f]{40}$")
HIDDEN_PLACEHOLDER = "{hidden}"


class Category(StrEnum):
    BUG = "bug"
    FEATURE = "feature"
    REFACTOR = "refactor"
    SECURITY = "security"


Language = Literal["python", "csharp"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ServiceConfig(_Strict):
    """How to set up and test one service of the target repo."""

    path: str
    language: Language
    tests_dir: str = "tests"
    setup: list[str] = Field(default_factory=list)
    run_hidden: list[str]
    run_full: list[str]
    # The target's CI checks beyond tests (lint, format, types), for scoring agent patches.
    run_lint: list[list[str]] = Field(default_factory=list)
    timeout_s: int = Field(default=900, gt=0)

    def owns(self, repo_path: str) -> bool:
        return PurePosixPath(repo_path).is_relative_to(self.path)

    def is_test_path(self, repo_path: str) -> bool:
        return PurePosixPath(repo_path).is_relative_to(PurePosixPath(self.path, self.tests_dir))


class BenchConfig(_Strict):
    repo_url: str
    task_id_pattern: str = r"^FB-\d{2}$"
    services: list[ServiceConfig] = Field(min_length=1)

    @classmethod
    def load(cls, path: Path) -> Self:
        return cls.model_validate(yaml.safe_load(path.read_text()))

    def service_for(self, repo_path: str) -> ServiceConfig | None:
        return next((s for s in self.services if s.owns(repo_path)), None)

    def service(self, path: str) -> ServiceConfig:
        for s in self.services:
            if s.path == path:
                return s
        raise KeyError(f"no service configured at {path}")

    def is_test_path(self, repo_path: str) -> bool:
        service = self.service_for(repo_path)
        return service is not None and service.is_test_path(repo_path)


class Task(_Strict):
    """One benchmark task, as written to tasks/<id>/task.yaml by the extractor."""

    id: str = Field(pattern=r"^[A-Z]+-\d+$")
    title: str = Field(min_length=1)
    category: Category
    service: str
    language: Language
    base_commit: str = Sha
    gold_commit: str = Sha
    gold_files: list[str] = Field(min_length=1)
    hidden_tests: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def _distinct_commits(self) -> Self:
        if self.base_commit == self.gold_commit:
            raise ValueError("base_commit and gold_commit must differ")
        return self

    @classmethod
    def load(cls, task_dir: Path) -> Self:
        return cls.model_validate(yaml.safe_load((task_dir / "task.yaml").read_text()))

    def dump_yaml(self) -> str:
        return yaml.safe_dump(self.model_dump(mode="json"), sort_keys=False, allow_unicode=True)


class RunResult(_Strict):
    command: str
    exit_code: int
    duration_s: float
    tail: str = Field(description="Last lines of combined output, for diagnosis")

    @property
    def passed(self) -> bool:
        return self.exit_code == 0


class TaskVerdict(_Strict):
    task_id: str
    category: Category
    language: Language
    valid: bool
    reason: str
    base_hidden: RunResult | None = None
    gold_hidden: RunResult | None = None
    gold_full: RunResult | None = None


class ValidationReport(_Strict):
    generated_at: datetime
    repo_head: str
    verdicts: list[TaskVerdict]

    @property
    def valid_count(self) -> int:
        return sum(v.valid for v in self.verdicts)
