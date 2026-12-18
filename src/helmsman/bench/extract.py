"""Build benchmark tasks from commits that carry a `Bench-Task:` trailer.

For a task commit C:
- base commit   = C's parent (what the agent is given)
- gold patch    = C's changes outside test directories (the reference solution)
- hidden tests  = C's added or modified test files, as they are at C

Tasks are found by trailer, never by hash, so rebasing Fairway only means
re-running the extractor.
"""

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from helmsman.bench.git import git, git_bytes
from helmsman.bench.models import BenchConfig, Category, Task

GENERATED = ("task.yaml", "gold.patch", "hidden_tests")
_SEP = "\x1f"


class ExtractError(ValueError):
    pass


@dataclass(frozen=True)
class TaskCommit:
    sha: str
    task_id: str
    category: str
    subject: str


def find_task_commits(repo: Path, ref: str = "HEAD") -> list[TaskCommit]:
    fmt = _SEP.join(
        [
            "%H",
            "%(trailers:key=Bench-Task,valueonly,separator=%x2C)",
            "%(trailers:key=Bench-Category,valueonly,separator=%x2C)",
            "%s",
        ]
    )
    out = git(repo, "log", "--reverse", f"--format={fmt}%x1e", ref)
    commits = []
    for record in out.split("\x1e"):
        record = record.strip("\n")
        if not record:
            continue
        sha, task_id, category, subject = record.split(_SEP)
        if task_id.strip():
            commits.append(TaskCommit(sha, task_id.strip(), category.strip(), subject))
    return commits


def _changed_files(repo: Path, base: str, gold: str) -> list[tuple[str, str]]:
    out = git(repo, "diff", "--name-status", "--no-renames", base, gold)
    return [(line[0], line.split("\t", 1)[1]) for line in out.splitlines() if line]


def build_task(
    repo: Path, config: BenchConfig, commit: TaskCommit
) -> tuple[Task, bytes, dict[str, bytes]]:
    if not re.fullmatch(config.task_id_pattern, commit.task_id):
        raise ExtractError(f"{commit.sha[:8]}: task id {commit.task_id!r} has the wrong format")
    try:
        category = Category(commit.category)
    except ValueError:
        raise ExtractError(
            f"{commit.task_id}: unknown Bench-Category {commit.category!r}"
        ) from None

    base = git(repo, "rev-parse", f"{commit.sha}^").strip()
    changes = _changed_files(repo, base, commit.sha)
    tests = [(status, path) for status, path in changes if config.is_test_path(path)]
    gold = [path for status, path in changes if not config.is_test_path(path)]

    deleted = [path for status, path in tests if status == "D"]
    if deleted:
        raise ExtractError(f"{commit.task_id}: deletes test files {deleted}; not supported")
    if not tests:
        raise ExtractError(f"{commit.task_id}: changes no tests, so it cannot be judged")
    if not gold:
        raise ExtractError(f"{commit.task_id}: changes only tests; there is nothing to solve")

    services = {s.path for _, p in changes if (s := config.service_for(p)) is not None}
    if len(services) != 1:
        raise ExtractError(f"{commit.task_id}: must touch exactly one service, touches {services}")
    service = config.service(services.pop())

    hidden = {path: git_bytes(repo, "show", f"{commit.sha}:{path}") for _, path in tests}
    patch = git_bytes(repo, "diff", "--binary", "--full-index", base, commit.sha, "--", *gold)
    task = Task(
        id=commit.task_id,
        title=commit.subject,
        category=category,
        service=service.path,
        language=service.language,
        base_commit=base,
        gold_commit=commit.sha,
        gold_files=sorted(gold),
        hidden_tests=sorted(hidden),
    )
    return task, patch, hidden


def write_task(tasks_dir: Path, task: Task, patch: bytes, hidden: dict[str, bytes]) -> Path:
    task_dir = tasks_dir / task.id
    task_dir.mkdir(parents=True, exist_ok=True)
    for name in GENERATED:
        target = task_dir / name
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
    (task_dir / "task.yaml").write_text(task.dump_yaml())
    (task_dir / "gold.patch").write_bytes(patch)
    for path, content in hidden.items():
        dest = task_dir / "hidden_tests" / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
    return task_dir


def extract(repo: Path, config: BenchConfig, tasks_dir: Path, ref: str = "HEAD") -> list[Task]:
    """Write every task found in `ref`'s history. Fails on duplicate ids or a missing issue."""
    commits = find_task_commits(repo, ref)
    ids = [c.task_id for c in commits]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise ExtractError(f"task ids used by more than one commit: {duplicates}")
    tasks = []
    for commit in commits:
        task, patch, hidden = build_task(repo, config, commit)
        if not (tasks_dir / task.id / "issue.md").is_file():
            raise ExtractError(f"{task.id}: write {tasks_dir / task.id / 'issue.md'} first")
        write_task(tasks_dir, task, patch, hidden)
        tasks.append(task)
    return tasks
