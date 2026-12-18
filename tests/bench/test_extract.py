from pathlib import Path

import pytest

from helmsman.bench.extract import ExtractError, extract, find_task_commits
from helmsman.bench.models import BenchConfig, Category, Task
from tests.bench.conftest import commit, sh, write


def test_finds_only_commits_with_a_trailer(repo: Path) -> None:
    found = find_task_commits(repo)
    assert [(c.task_id, c.category, c.subject) for c in found] == [
        ("T-01", "bug", "fix: add adds"),
        ("T-02", "feature", "feat: mul"),
    ]


def test_extract_writes_task_patch_and_hidden_tests(
    repo: Path, config: BenchConfig, tasks_dir: Path
) -> None:
    tasks = extract(repo, config, tasks_dir)

    t1 = Task.load(tasks_dir / "T-01")
    assert t1 == tasks[0]
    assert t1.category is Category.BUG
    assert t1.language == "python"
    assert t1.base_commit == sh(repo, "rev-parse", "HEAD~3").strip()
    assert t1.gold_commit == sh(repo, "rev-parse", "HEAD~2").strip()
    assert t1.gold_files == ["services/calc/calc.py"]
    assert t1.hidden_tests == ["services/calc/tests/test_add.py"]

    patch = (tasks_dir / "T-01" / "gold.patch").read_text()
    assert "services/calc/calc.py" in patch
    assert "test_add" not in patch
    hidden = tasks_dir / "T-01" / "hidden_tests" / "services/calc/tests/test_add.py"
    assert "add(2, 3) == 5" in hidden.read_text()


def test_modified_test_files_are_hidden_at_their_gold_version(
    repo: Path, config: BenchConfig, tasks_dir: Path
) -> None:
    extract(repo, config, tasks_dir)
    t2 = Task.load(tasks_dir / "T-02")
    assert t2.hidden_tests == ["services/calc/tests/test_smoke.py"]
    hidden = tasks_dir / "T-02" / "hidden_tests" / "services/calc/tests/test_smoke.py"
    assert "calc.mul" in hidden.read_text()


def test_re_extracting_replaces_generated_files_but_keeps_the_issue(
    repo: Path, config: BenchConfig, tasks_dir: Path
) -> None:
    extract(repo, config, tasks_dir)
    stale = tasks_dir / "T-01" / "hidden_tests" / "stale.py"
    stale.write_text("old")
    extract(repo, config, tasks_dir)
    assert not stale.exists()
    assert (tasks_dir / "T-01" / "issue.md").read_text() == "# T-01\n"


def test_missing_issue_is_an_error(repo: Path, config: BenchConfig, tasks_dir: Path) -> None:
    (tasks_dir / "T-02" / "issue.md").unlink()
    with pytest.raises(ExtractError, match="T-02.*issue.md"):
        extract(repo, config, tasks_dir)


def test_task_without_tests_is_rejected(repo: Path, config: BenchConfig, tasks_dir: Path) -> None:
    write(repo, "services/calc/calc.py", "def add(a, b):\n    return b + a\n")
    commit(repo, "refactor\n\nBench-Task: T-03\nBench-Category: refactor")
    write(tasks_dir, "T-03/issue.md", "x")
    with pytest.raises(ExtractError, match="changes no tests"):
        extract(repo, config, tasks_dir)


def test_duplicate_ids_are_rejected(repo: Path, config: BenchConfig, tasks_dir: Path) -> None:
    write(repo, "services/calc/calc.py", "def add(a, b):\n    return int(a) + int(b)\n")
    write(
        repo,
        "services/calc/tests/test_int.py",
        "from calc import add\n\n\ndef test():\n    assert add('1', 2) == 3\n",
    )
    commit(repo, "again\n\nBench-Task: T-01\nBench-Category: bug")
    with pytest.raises(ExtractError, match="more than one commit"):
        extract(repo, config, tasks_dir)


def test_unknown_category_is_rejected(repo: Path, config: BenchConfig, tasks_dir: Path) -> None:
    write(repo, "services/calc/calc.py", "def add(a, b):\n    return sum((a, b))\n")
    write(repo, "services/calc/tests/test_sum.py", "def test():\n    assert True\n")
    commit(repo, "x\n\nBench-Task: T-04\nBench-Category: chore")
    write(tasks_dir, "T-04/issue.md", "x")
    with pytest.raises(ExtractError, match="unknown Bench-Category"):
        extract(repo, config, tasks_dir)
