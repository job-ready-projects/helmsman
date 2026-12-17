"""A tiny target repo with the same shape as Fairway, built fresh for each test."""

import subprocess
import sys
from pathlib import Path

import pytest

from helmsman.bench.models import BenchConfig, ServiceConfig

PYTEST = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]


def sh(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def write(repo: Path, path: str, text: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)


def commit(repo: Path, message: str) -> str:
    sh(repo, "add", "-A")
    sh(repo, "commit", "-q", "-m", message)
    return sh(repo, "rev-parse", "HEAD").strip()


@pytest.fixture
def config() -> BenchConfig:
    return BenchConfig(
        repo_url="file://local",
        task_id_pattern=r"^T-\d{2}$",
        services=[
            ServiceConfig(
                path="services/calc",
                language="python",
                run_hidden=[*PYTEST, "{hidden}"],
                run_full=PYTEST,
                timeout_s=120,
            )
        ],
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """History: base (buggy add) -> T-01 fixes add -> plain commit -> T-02 adds mul."""
    repo = tmp_path / "target"
    repo.mkdir()
    sh(repo, "init", "-q", "-b", "main")
    sh(repo, "config", "user.email", "test@example.invalid")
    sh(repo, "config", "user.name", "Test")
    write(repo, "services/calc/conftest.py", "")
    write(repo, "services/calc/calc.py", "def add(a, b):\n    return a - b\n")
    write(
        repo,
        "services/calc/tests/test_smoke.py",
        "import calc\n\n\ndef test_import():\n    assert calc\n",
    )
    commit(repo, "base")

    write(repo, "services/calc/calc.py", "def add(a, b):\n    return a + b\n")
    write(
        repo,
        "services/calc/tests/test_add.py",
        "from calc import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n",
    )
    commit(repo, "fix: add adds\n\nBench-Task: T-01\nBench-Category: bug")

    write(repo, "README.md", "calc\n")
    commit(repo, "docs: readme")

    write(
        repo,
        "services/calc/calc.py",
        "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n",
    )
    write(
        repo,
        "services/calc/tests/test_smoke.py",
        "import calc\n\n\ndef test_import():\n    assert calc.mul\n",
    )
    commit(repo, "feat: mul\n\nBench-Task: T-02\nBench-Category: feature")
    return repo


@pytest.fixture
def tasks_dir(tmp_path: Path) -> Path:
    tasks = tmp_path / "tasks"
    for task_id in ("T-01", "T-02"):
        write(tasks, f"{task_id}/issue.md", f"# {task_id}\n")
    return tasks
