"""Run store: runs, steps, tool_calls (append-only) and approvals.

SQLAlchemy Core so the same code runs on SQLite locally and Azure SQL later.
`tool_calls` is an audit log: this module offers no way to update or delete it.
"""

import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Engine,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    insert,
    select,
    update,
)

metadata = MetaData()

runs = Table(
    "runs",
    metadata,
    Column("id", String(40), primary_key=True),
    Column("issue_ref", String(200), nullable=False),
    Column("repo_url", String(300), nullable=False),
    Column("status", String(30), nullable=False),
    Column("status_reason", Text, nullable=False, default=""),
    Column("config", JSON, nullable=False),
    Column("usage", JSON, nullable=False, default=dict),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

steps = Table(
    "steps",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("run_id", String(40), ForeignKey("runs.id"), nullable=False, index=True),
    Column("step", String(30), nullable=False),
    Column("attempt", Integer, nullable=False),
    Column("status", String(20), nullable=False),
    Column("decided_by", String(20), nullable=False),
    Column("rationale", Text, nullable=False),
    Column("output", JSON, nullable=False),
    Column("started_at", DateTime(timezone=True), nullable=False),
    Column("finished_at", DateTime(timezone=True), nullable=False),
)

tool_calls = Table(
    "tool_calls",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("run_id", String(40), ForeignKey("runs.id"), nullable=False, index=True),
    Column("step", String(30), nullable=False),
    Column("attempt", Integer, nullable=False),
    Column("tool", String(60), nullable=False),
    Column("args", JSON, nullable=False),
    Column("allowed", Boolean, nullable=False),
    Column("policy_reason", Text, nullable=False),
    Column("result_preview", Text, nullable=False),
    Column("duration_ms", Float, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

approvals = Table(
    "approvals",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("run_id", String(40), ForeignKey("runs.id"), nullable=False, index=True),
    Column("kind", String(30), nullable=False),
    Column("actor", String(100), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


def _now() -> datetime:
    return datetime.now(UTC)


def _jsonable(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


class RunStore:
    def __init__(self, url: str) -> None:
        self.engine: Engine = create_engine(url)
        metadata.create_all(self.engine)
        if self.engine.dialect.name == "sqlite":
            with self.engine.begin() as conn:
                for verb in ("UPDATE", "DELETE"):
                    conn.exec_driver_sql(
                        f"CREATE TRIGGER IF NOT EXISTS tool_calls_no_{verb.lower()} "
                        f"BEFORE {verb} ON tool_calls BEGIN "
                        "SELECT RAISE(ABORT, 'tool_calls is append-only'); END"
                    )

    # runs ---------------------------------------------------------------
    def create_run(
        self, run_id: str, issue_ref: str, repo_url: str, config: dict[str, Any]
    ) -> None:
        now = _now()
        with self.engine.begin() as conn:
            conn.execute(
                insert(runs).values(
                    id=run_id,
                    issue_ref=issue_ref,
                    repo_url=repo_url,
                    status="running",
                    status_reason="",
                    config=_jsonable(config),
                    usage={},
                    created_at=now,
                    updated_at=now,
                )
            )

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(select(runs).where(runs.c.id == run_id)).mappings().first()
        return dict(row) if row else None

    def finish_run(self, run_id: str, status: str, reason: str, usage: dict[str, Any]) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                update(runs)
                .where(runs.c.id == run_id)
                .values(
                    status=status, status_reason=reason, usage=_jsonable(usage), updated_at=_now()
                )
            )

    def save_usage(self, run_id: str, usage: dict[str, Any]) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                update(runs)
                .where(runs.c.id == run_id)
                .values(usage=_jsonable(usage), updated_at=_now())
            )

    # steps --------------------------------------------------------------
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
    ) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                insert(steps).values(
                    run_id=run_id,
                    step=step,
                    attempt=attempt,
                    status=status,
                    decided_by=decided_by,
                    rationale=rationale,
                    output=_jsonable(output),
                    started_at=started_at,
                    finished_at=_now(),
                )
            )

    def steps_for(self, run_id: str) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(steps).where(steps.c.run_id == run_id).order_by(steps.c.id)
            ).mappings()
            return [dict(r) for r in rows]

    # tool calls (append-only) -------------------------------------------
    def append_tool_call(
        self,
        run_id: str,
        step: str,
        attempt: int,
        tool: str,
        args: dict[str, Any],
        allowed: bool,
        policy_reason: str,
        result_preview: str,
        duration_ms: float,
    ) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                insert(tool_calls).values(
                    run_id=run_id,
                    step=step,
                    attempt=attempt,
                    tool=tool,
                    args=_jsonable(args),
                    allowed=allowed,
                    policy_reason=policy_reason,
                    result_preview=result_preview[:2000],
                    duration_ms=duration_ms,
                    created_at=_now(),
                )
            )

    def tool_calls_for(self, run_id: str) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(tool_calls).where(tool_calls.c.run_id == run_id).order_by(tool_calls.c.id)
            ).mappings()
            return [dict(r) for r in rows]
