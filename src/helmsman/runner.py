"""Wires a run together: config, prompts, store, usage, PR sink, state machine.

Secrets (the GitHub token, API keys) live only in this process; the agent's
commands run with a scrubbed environment (see agent.tools.agent_env)."""

import os
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from helmsman.config import REPO_ROOT, HelmsmanConfig
from helmsman.github import FallbackPullRequests, GitHubPullRequests, LocalPullRequestDraft
from helmsman.llm import Usage
from helmsman.pipeline.machine import StateMachine
from helmsman.pipeline.models import Issue
from helmsman.pipeline.steps import Pipeline
from helmsman.prompts import load_prompt
from helmsman.store import RunStore

RUNS_DIR = REPO_ROOT / ".helmsman" / "runs"
TOKEN_ENV = "HELMSMAN_GITHUB_TOKEN"  # noqa: S105 - the variable name, not a secret


@dataclass
class RunResult:
    run_id: str
    status: str
    reason: str
    run_dir: Path
    usage: dict[str, Any]
    seconds: float


def default_store(runs_dir: Path = RUNS_DIR) -> RunStore:
    runs_dir.mkdir(parents=True, exist_ok=True)
    return RunStore(f"sqlite:///{runs_dir / 'helmsman.db'}")


def new_run_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]


def build_pipeline(
    run_id: str,
    issue: Issue,
    config: HelmsmanConfig,
    store: RunStore,
    runs_dir: Path,
    usage: Usage,
    pr_mode: str,
) -> Pipeline:
    token = os.environ.get(TOKEN_ENV) or None
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    local = LocalPullRequestDraft(config.target.repo_url, run_dir)
    if pr_mode == "local" or not token:
        sink: Any = local
        note = (lambda: "local mode") if pr_mode == "local" else (lambda: "no token")
    else:
        fallback = FallbackPullRequests(GitHubPullRequests(config.target.repo_url, token), local)
        sink = fallback
        note = lambda: fallback.used_fallback  # noqa: E731
    return Pipeline(
        run_id=run_id,
        issue=issue,
        config=config,
        store=store,
        run_dir=run_dir,
        prompts={"groomer": load_prompt("groomer"), "developer": load_prompt("developer")},
        usage=usage,
        deadline=time.monotonic() + config.budgets.max_wall_seconds,
        pr_sink=sink,
        github_token=token,
        pr_mode_note=note,
    )


def execute(
    issue: Issue,
    config: HelmsmanConfig,
    store: RunStore,
    runs_dir: Path = RUNS_DIR,
    pr_mode: str = "auto",
    run_id: str | None = None,
) -> RunResult:
    """Start a run, or resume one when run_id names an existing run."""
    start = time.monotonic()
    usage = Usage()
    existing = store.get_run(run_id) if run_id else None
    if existing:
        saved = existing["usage"] or {}
        usage.by_model = {k: list(v) for k, v in saved.get("by_model", {}).items()}
        usage.usd = float(saved.get("usd", 0.0))
        usage.calls = int(saved.get("calls", 0))
    else:
        run_id = run_id or new_run_id()
        store.create_run(
            run_id,
            issue.ref,
            config.target.repo_url,
            {"issue": issue.model_dump(), "pr_mode": pr_mode, "config": config.model_dump()},
        )
    assert run_id is not None  # for the type checker  # noqa: S101
    pipeline = build_pipeline(run_id, issue, config, store, runs_dir, usage, pr_mode)
    status, reason = StateMachine(store, run_id, pipeline.handlers()).run()
    store.finish_run(run_id, status, reason, usage.to_dict())
    return RunResult(
        run_id, status, reason, runs_dir / run_id, usage.to_dict(), time.monotonic() - start
    )
