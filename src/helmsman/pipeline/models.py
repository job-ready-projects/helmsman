"""Typed records for the pipeline: steps, outcomes, the issue and the grooming spec."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Step(StrEnum):
    INTAKE = "intake"
    RETRIEVE = "retrieve"
    GROOM = "groom"
    CLARIFY = "clarify"
    RISK = "risk"
    PLAN = "plan"
    APPROVAL = "approval"
    IMPLEMENT = "implement"
    TEST = "test"
    SECURITY = "security"
    AC_VALIDATION = "ac_validation"
    OPEN_PR = "open_pr"


ORDER: list[Step] = list(Step)

DecidedBy = Literal["code", "model", "search", "pass-through"]
Status = Literal["done", "stop", "failed"]


@dataclass(frozen=True)
class Outcome:
    """What a step decided. `goto` sends the machine somewhere other than the next step."""

    status: Status
    decided_by: DecidedBy
    rationale: str
    output: dict[str, Any] = field(default_factory=dict)
    goto: Step | None = None


class Issue(BaseModel):
    ref: str = Field(description="e.g. job-ready-projects/fairway-sandbox#12 or a file path")
    title: str
    body: str
    labels: list[str] = Field(default_factory=list)


class Criterion(BaseModel):
    id: str = Field(description="AC1, AC2, ... in order")
    given: str
    when: str
    then: str


class GroomingResult(BaseModel):
    """What the grooming model returns. Kept simple for the model; code checks the rest."""

    summary: str
    acceptance_criteria: list[Criterion]
    in_scope: list[str]
    out_of_scope: list[str]
    open_questions: list[str]
    risk_hint: Literal["low", "medium", "high"]


def grooming_problems(result: GroomingResult) -> list[str]:
    """Deterministic checks on the model's spec. An empty list means it is usable."""
    problems = []
    count = len(result.acceptance_criteria)
    if not 1 <= count <= 6:
        problems.append(f"expected 1 to 6 acceptance criteria, got {count}")
    ids = [c.id for c in result.acceptance_criteria]
    if ids != [f"AC{i}" for i in range(1, count + 1)]:
        problems.append(f"criterion ids must be AC1..AC{count} in order, got {ids}")
    for c in result.acceptance_criteria:
        if not (c.given.strip() and c.when.strip() and c.then.strip()):
            problems.append(f"{c.id} has an empty Given, When or Then")
    if not result.summary.strip():
        problems.append("summary is empty")
    return problems
