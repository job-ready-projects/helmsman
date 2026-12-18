"""Check that every task is well-formed: hidden tests fail at base and pass with the gold patch.

Each task runs in its own directory made with `git archive` (files only, no
history), which is close to what the agent sees: a checkout of the base commit
and nothing from the future.
"""

import io
import os
import shutil
import subprocess
import tarfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from helmsman.bench.git import git, git_bytes
from helmsman.bench.models import (
    HIDDEN_PLACEHOLDER,
    BenchConfig,
    RunResult,
    ServiceConfig,
    Task,
    TaskVerdict,
    ValidationReport,
)

TAIL_LINES = 25
# Variables that would change how the target's tests behave; validation runs the defaults.
# VIRTUAL_ENV belongs to helmsman's own environment, not the target's.
SCRUBBED_ENV = (
    "FAIRWAY_TEST_DATABASE_URL",
    "FAIRWAY_DATABASE_URL",
    "FAIRWAY_API_KEY",
    "VIRTUAL_ENV",
)


def _env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in SCRUBBED_ENV}
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", PYTHONDONTWRITEBYTECODE="1")
    return env


def run(cmd: list[str], cwd: Path, timeout_s: int) -> RunResult:
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            env=_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        code, output = proc.returncode, proc.stdout
    except subprocess.TimeoutExpired as exc:
        code = 124
        raw: object = exc.stdout
        partial = raw.decode(errors="replace") if isinstance(raw, bytes) else str(raw or "")
        output = f"timed out after {timeout_s}s\n{partial}"
    except FileNotFoundError as exc:
        code, output = 127, str(exc)
    tail = "\n".join(output.strip().splitlines()[-TAIL_LINES:])
    return RunResult(
        command=" ".join(cmd),
        exit_code=code,
        duration_s=round(time.monotonic() - start, 2),
        tail=tail,
    )


def materialise(repo: Path, commit: str, dest: Path) -> None:
    """Write the tree of `commit` into `dest` with no .git directory."""
    archive = git_bytes(repo, "archive", "--format=tar", commit)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest, filter="data")


def hidden_command(service: ServiceConfig, task: Task) -> list[str]:
    """`run_hidden` with {hidden} replaced by the hidden test modules, relative to the service."""
    modules = [
        str(PurePosixPath(p).relative_to(service.path))
        for p in task.hidden_tests
        if service.language != "python" or PurePosixPath(p).name.startswith("test_")
    ]
    if HIDDEN_PLACEHOLDER in service.run_hidden and not modules:
        return list(service.run_full)
    cmd: list[str] = []
    for part in service.run_hidden:
        cmd.extend(modules if part == HIDDEN_PLACEHOLDER else [part])
    return cmd


def validate_task(task_dir: Path, repo: Path, config: BenchConfig, work_dir: Path) -> TaskVerdict:
    task = Task.load(task_dir)
    service = config.service(task.service)
    ws = work_dir / task.id
    if ws.exists():
        shutil.rmtree(ws)
    ws.mkdir(parents=True)

    def verdict(valid: bool, reason: str, **runs: RunResult | None) -> TaskVerdict:
        return TaskVerdict(
            task_id=task.id,
            category=task.category,
            language=task.language,
            valid=valid,
            reason=reason,
            **runs,
        )

    materialise(repo, task.base_commit, ws)
    for path in task.hidden_tests:
        dest = ws / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(task_dir / "hidden_tests" / path, dest)

    svc_dir = ws / service.path
    if service.setup and not (setup := run(service.setup, svc_dir, service.timeout_s)).passed:
        return verdict(False, "setup failed at base", base_hidden=setup)
    base_hidden = run(hidden_command(service, task), svc_dir, service.timeout_s)
    if base_hidden.passed:
        return verdict(
            False, "hidden tests already pass at the base commit", base_hidden=base_hidden
        )

    patch = run(
        ["git", "apply", "--whitespace=nowarn", str((task_dir / "gold.patch").resolve())], ws, 60
    )
    if not patch.passed:
        return verdict(
            False,
            "gold patch does not apply to the base commit",
            base_hidden=base_hidden,
            gold_hidden=patch,
        )
    if service.setup and not (setup := run(service.setup, svc_dir, service.timeout_s)).passed:
        return verdict(
            False,
            "setup failed after applying the gold patch",
            base_hidden=base_hidden,
            gold_hidden=setup,
        )

    gold_hidden = run(hidden_command(service, task), svc_dir, service.timeout_s)
    gold_full = run(service.run_full, svc_dir, service.timeout_s)
    if not gold_hidden.passed:
        reason = "hidden tests fail with the gold patch"
    elif not gold_full.passed:
        reason = "full suite fails with the gold patch"
    else:
        reason = "ok"
    return verdict(
        gold_hidden.passed and gold_full.passed,
        reason,
        base_hidden=base_hidden,
        gold_hidden=gold_hidden,
        gold_full=gold_full,
    )


def validate_all(
    tasks_dir: Path,
    repo: Path,
    config: BenchConfig,
    work_dir: Path,
    only: set[str] | None = None,
    workers: int = 4,
    progress: Callable[[TaskVerdict], None] | None = None,
) -> ValidationReport:
    task_dirs = sorted(d for d in tasks_dir.iterdir() if (d / "task.yaml").is_file())
    if only:
        task_dirs = [d for d in task_dirs if d.name in only]

    def one(task_dir: Path) -> TaskVerdict:
        result = validate_task(task_dir, repo, config, work_dir)
        if progress:
            progress(result)
        return result

    with ThreadPoolExecutor(max_workers=workers) as pool:
        verdicts = list(pool.map(one, task_dirs))
    return ValidationReport(
        generated_at=datetime.now(UTC),
        repo_head=git(repo, "rev-parse", "HEAD").strip(),
        verdicts=verdicts,
    )
