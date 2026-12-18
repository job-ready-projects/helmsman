import contextlib
import tempfile
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from helmsman.pipeline.machine import Handler, Progress, StateMachine, StepCrashed, replay
from helmsman.pipeline.models import ORDER, Outcome, Step
from helmsman.store import RunStore


def passing(log: list[Step]) -> dict[Step, Handler]:
    def make(step: Step) -> Handler:
        def h(p: Progress) -> Outcome:
            log.append(step)
            return Outcome("done", "code", "ok", {"step": step.value})

        return h

    return {s: make(s) for s in ORDER}


def new_store(tmp: Path, name: str = "h") -> RunStore:
    store = RunStore(f"sqlite:///{tmp / name}.db")
    store.create_run("r", "i", "u", {})
    return store


def test_runs_every_step_in_order(tmp_path: Path) -> None:
    log: list[Step] = []
    assert StateMachine(new_store(tmp_path), "r", passing(log)).run() == (
        "done",
        "all steps complete",
    )
    assert log == ORDER


def test_needs_a_handler_for_every_step(tmp_path: Path) -> None:
    handlers = passing([])
    del handlers[Step.SECURITY]
    with pytest.raises(ValueError, match="security"):
        StateMachine(new_store(tmp_path), "r", handlers)


def test_stop_ends_the_run_and_is_final(tmp_path: Path) -> None:
    log: list[Step] = []
    handlers = passing(log)
    handlers[Step.GROOM] = lambda p: Outcome("stop", "model", "unclear issue")
    store = new_store(tmp_path)
    assert StateMachine(store, "r", handlers).run() == ("stop", "groom: unclear issue")
    assert StateMachine(store, "r", handlers).run() == ("stop", "groom: unclear issue")
    assert log == [Step.INTAKE, Step.RETRIEVE]


def test_goto_loops_test_back_to_implement(tmp_path: Path) -> None:
    log: list[Step] = []
    handlers = passing(log)

    def test_step(p: Progress) -> Outcome:
        log.append(Step.TEST)
        if p.attempts[Step.IMPLEMENT] < 3:
            return Outcome("done", "code", "fail", {"passed": False}, goto=Step.IMPLEMENT)
        return Outcome("done", "code", "pass", {"passed": True})

    handlers[Step.TEST] = test_step
    store = new_store(tmp_path)
    assert StateMachine(store, "r", handlers).run()[0] == "done"
    assert log.count(Step.IMPLEMENT) == 3
    assert [r["attempt"] for r in store.steps_for("r") if r["step"] == "test"] == [1, 2, 3]
    assert replay(store.steps_for("r")).outputs[Step.TEST] == {"passed": True}


def _signature(store: RunStore) -> list[tuple[Any, ...]]:
    return [
        (r["step"], r["attempt"], r["status"], r["output"].get("_goto"))
        for r in store.steps_for("r")
    ]


@settings(max_examples=30, deadline=None)
@given(crash_at=st.integers(min_value=0, max_value=14), loops=st.integers(min_value=1, max_value=3))
def test_crash_and_resume_matches_an_uninterrupted_run(crash_at: int, loops: int) -> None:
    """Crash at any handler call, resume, and the recorded history is the same as
    a run that never crashed."""

    def handlers(crash: list[int] | None) -> dict[Step, Handler]:
        calls = [0]

        def make(step: Step) -> Handler:
            def h(p: Progress) -> Outcome:
                calls[0] += 1
                if crash is not None and calls[0] - 1 == crash[0]:
                    crash[0] = -1
                    raise RuntimeError("power cut")
                if step is Step.TEST and p.attempts[Step.IMPLEMENT] < loops:
                    return Outcome("done", "code", "fail", goto=Step.IMPLEMENT)
                return Outcome("done", "code", "ok")

            return h

        return {s: make(s) for s in ORDER}

    with tempfile.TemporaryDirectory() as d:
        clean = new_store(Path(d), "clean")
        StateMachine(clean, "r", handlers(None)).run()
        crashed = new_store(Path(d), "crashed")
        crash = [crash_at]
        hs = handlers(crash)
        with contextlib.suppress(StepCrashed):
            StateMachine(crashed, "r", hs).run()
        StateMachine(crashed, "r", hs).run()
        assert _signature(crashed) == _signature(clean)
