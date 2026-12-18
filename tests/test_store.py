from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import delete, update
from sqlalchemy.exc import DatabaseError

from helmsman.store import RunStore, tool_calls


@pytest.fixture
def store(tmp_path: Path) -> RunStore:
    s = RunStore(f"sqlite:///{tmp_path / 'h.db'}")
    s.create_run("r1", "issue#1", "https://github.com/o/r.git", {"k": 1})
    return s


def test_run_lifecycle(store: RunStore) -> None:
    store.record_step("r1", "intake", 1, "done", "code", "ok", {"a": 1}, datetime.now(UTC))
    store.save_usage("r1", {"calls": 2})
    store.finish_run("r1", "done", "all steps complete", {"calls": 3})
    run = store.get_run("r1")
    assert run is not None
    assert (run["status"], run["usage"]["calls"]) == ("done", 3)
    assert [s["step"] for s in store.steps_for("r1")] == ["intake"]


def test_tool_calls_are_append_only(store: RunStore) -> None:
    store.append_tool_call("r1", "implement", 1, "read_file", {"path": "a"}, True, "ok", "x", 1.0)
    store.append_tool_call(
        "r1", "implement", 1, "write_file", {"path": ".git/x"}, False, "no", "", 0
    )
    with pytest.raises(DatabaseError, match="append-only"), store.engine.begin() as conn:
        conn.execute(update(tool_calls).values(allowed=True))
    with pytest.raises(DatabaseError, match="append-only"), store.engine.begin() as conn:
        conn.execute(delete(tool_calls))
    assert [c["allowed"] for c in store.tool_calls_for("r1")] == [True, False]


def test_result_preview_is_capped(store: RunStore) -> None:
    store.append_tool_call("r1", "implement", 1, "read_file", {}, True, "ok", "x" * 10_000, 1.0)
    assert len(store.tool_calls_for("r1")[0]["result_preview"]) == 2000
