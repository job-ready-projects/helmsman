"""Score an agent's patch on one task, the way SWE-bench does: apply it to the
base, put the hidden tests in place (they win over any test edits the agent
made to the same files), then run the hidden tests and the full suite.

resolved  = hidden tests and full suite pass
ci_clean  = resolved, and the target's own CI checks (lint, format, types) pass
"""

import shutil
from pathlib import Path

from pydantic import BaseModel

from helmsman.bench.models import BenchConfig, RunResult, Task
from helmsman.bench.validate import hidden_command, materialise, run


class Score(BaseModel):
    task_id: str
    applied: bool
    resolved: bool
    ci_clean: bool
    hidden: RunResult | None = None
    full: RunResult | None = None
    lint: list[RunResult] = []
    note: str = ""


def score_patch(
    task_dir: Path, patch: Path, repo: Path, config: BenchConfig, work_dir: Path
) -> Score:
    task = Task.load(task_dir)
    service = config.service(task.service)
    ws = work_dir / f"score-{task.id}"
    if ws.exists():
        shutil.rmtree(ws)
    ws.mkdir(parents=True)
    materialise(repo, task.base_commit, ws)
    applied = run(["git", "apply", "--whitespace=nowarn", str(patch.resolve())], ws, 60)
    if not applied.passed:
        return Score(
            task_id=task.id,
            applied=False,
            resolved=False,
            ci_clean=False,
            note="patch does not apply to the base commit: " + applied.tail[-300:],
        )
    for path in task.hidden_tests:
        dest = ws / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(task_dir / "hidden_tests" / path, dest)
    svc = ws / service.path
    if service.setup and not (setup := run(service.setup, svc, service.timeout_s)).passed:
        return Score(
            task_id=task.id,
            applied=True,
            resolved=False,
            ci_clean=False,
            note="setup failed: " + setup.tail[-300:],
        )
    hidden = run(hidden_command(service, task), svc, service.timeout_s)
    full = run(service.run_full, svc, service.timeout_s)
    lint = [run(cmd, svc, service.timeout_s) for cmd in service.run_lint]
    resolved = hidden.passed and full.passed
    return Score(
        task_id=task.id,
        applied=True,
        resolved=resolved,
        ci_clean=resolved and all(r.passed for r in lint),
        hidden=hidden,
        full=full,
        lint=lint,
    )
