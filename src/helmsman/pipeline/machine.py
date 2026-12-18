"""The pipeline state machine.

Steps run in a fixed order. After each step its outcome is written to the
store before anything else happens, so a crashed run resumes at the first step
without a recorded outcome. Steps must therefore be idempotent: running one
again after a crash gives the same result as running it once.
"""

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

from helmsman.pipeline.models import ORDER, Outcome, Step


class StepStore(Protocol):
    def steps_for(self, run_id: str) -> list[dict[str, Any]]: ...

    def record_step(
        self,
        run_id: str,
        step: str,
        attempt: int,
        status: str,
        decided_by: str,
        rationale: str,
        output: dict[str, Any],
        started_at: datetime,
    ) -> None: ...


@dataclass
class Progress:
    """Where a run stands, rebuilt from its recorded steps."""

    position: Step | None = ORDER[0]
    outputs: dict[Step, dict[str, Any]] = field(default_factory=dict)
    attempts: Counter[Step] = field(default_factory=Counter)
    final: tuple[str, str] | None = None  # (status, reason) once the run has ended


def replay(records: list[dict[str, Any]]) -> Progress:
    progress = Progress()
    for rec in records:
        step = Step(rec["step"])
        progress.attempts[step] += 1
        if rec["status"] != "done":
            progress.final = (rec["status"], f"{step.value}: {rec['rationale']}")
            progress.position = None
            return progress
        progress.outputs[step] = rec["output"]
        goto = rec["output"].get("_goto")
        progress.position = Step(goto) if goto else _next(step)
    if progress.position is None:
        progress.final = ("done", "all steps complete")
    return progress


def _next(step: Step) -> Step | None:
    i = ORDER.index(step)
    return ORDER[i + 1] if i + 1 < len(ORDER) else None


Handler = Callable[[Progress], Outcome]


class StateMachine:
    def __init__(self, store: StepStore, run_id: str, handlers: dict[Step, Handler]) -> None:
        missing = set(ORDER) - set(handlers)
        if missing:
            raise ValueError(f"no handler for steps: {sorted(m.value for m in missing)}")
        self.store = store
        self.run_id = run_id
        self.handlers = handlers

    def progress(self) -> Progress:
        return replay(self.store.steps_for(self.run_id))

    def run(self) -> tuple[str, str]:
        """Run (or resume) until the end or a stop. Returns (status, reason)."""
        progress = self.progress()
        while progress.final is None and progress.position is not None:
            step = progress.position
            started = datetime.now(UTC)
            try:
                outcome = self.handlers[step](progress)
            except Exception as exc:  # noqa: BLE001 - wrap and re-raise; nothing is recorded
                raise StepCrashed(step, exc) from exc
            output = dict(outcome.output)
            if outcome.goto is not None:
                output["_goto"] = outcome.goto.value
            self.store.record_step(
                self.run_id,
                step.value,
                progress.attempts[step] + 1,
                outcome.status,
                outcome.decided_by,
                outcome.rationale,
                output,
                started,
            )
            progress = self.progress()
        return progress.final or ("done", "all steps complete")


class StepCrashed(RuntimeError):
    """A handler raised. Nothing was recorded for the step, so `run` resumes there."""

    def __init__(self, step: Step, cause: Exception) -> None:
        super().__init__(f"step {step.value} crashed: {type(cause).__name__}: {cause}")
        self.step = step
