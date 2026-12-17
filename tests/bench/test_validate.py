from pathlib import Path

from helmsman.bench.extract import extract
from helmsman.bench.models import BenchConfig
from helmsman.bench.report import render_markdown
from helmsman.bench.validate import hidden_command, validate_all, validate_task
from tests.bench.conftest import commit, write


def test_well_formed_tasks_are_valid(
    repo: Path, config: BenchConfig, tasks_dir: Path, tmp_path: Path
) -> None:
    extract(repo, config, tasks_dir)
    report = validate_all(tasks_dir, repo, config, tmp_path / "work", workers=2)

    assert [(v.task_id, v.valid, v.reason) for v in report.verdicts] == [
        ("T-01", True, "ok"),
        ("T-02", True, "ok"),
    ]
    t1 = report.verdicts[0]
    assert t1.base_hidden is not None and not t1.base_hidden.passed
    assert t1.gold_hidden is not None and t1.gold_hidden.passed
    assert "2 of 2 tasks valid" in render_markdown(report)


def test_workspace_has_no_git_history(
    repo: Path, config: BenchConfig, tasks_dir: Path, tmp_path: Path
) -> None:
    extract(repo, config, tasks_dir)
    validate_task(tasks_dir / "T-01", repo, config, tmp_path / "work")
    assert not (tmp_path / "work" / "T-01" / ".git").exists()


def test_task_whose_tests_already_pass_at_base_is_invalid(
    repo: Path, config: BenchConfig, tasks_dir: Path, tmp_path: Path
) -> None:
    write(repo, "services/calc/calc.py", "def add(a, b):\n    return a + b  # same behaviour\n")
    write(
        repo,
        "services/calc/tests/test_more.py",
        "from calc import add\n\n\ndef test():\n    assert add(1, 1) == 2\n",
    )
    commit(repo, "noop\n\nBench-Task: T-05\nBench-Category: refactor")
    write(tasks_dir, "T-05/issue.md", "x")
    extract(repo, config, tasks_dir)

    verdict = validate_task(tasks_dir / "T-05", repo, config, tmp_path / "work")

    assert not verdict.valid
    assert verdict.reason == "hidden tests already pass at the base commit"


def test_task_whose_hidden_tests_fail_with_the_gold_patch_is_invalid(
    repo: Path, config: BenchConfig, tasks_dir: Path, tmp_path: Path
) -> None:
    write(
        repo,
        "services/calc/calc.py",
        "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n\n\nflag = 1\n",
    )
    write(
        repo,
        "services/calc/tests/test_breaks.py",
        "from calc import flag\n\n\ndef test():\n    assert flag\n",
    )
    write(repo, "services/calc/tests/test_victim.py", "def test():\n    assert False\n")
    commit(repo, "bad\n\nBench-Task: T-06\nBench-Category: feature")
    write(tasks_dir, "T-06/issue.md", "x")
    extract(repo, config, tasks_dir)

    verdict = validate_task(tasks_dir / "T-06", repo, config, tmp_path / "work")

    assert not verdict.valid
    assert verdict.reason == "hidden tests fail with the gold patch"


def test_hidden_command_runs_only_test_modules(
    repo: Path, config: BenchConfig, tasks_dir: Path
) -> None:
    from helmsman.bench.models import Task

    extract(repo, config, tasks_dir)
    task = Task.load(tasks_dir / "T-01")
    cmd = hidden_command(config.services[0], task)
    assert cmd[-1] == "tests/test_add.py"


def test_summary_line_prefers_the_test_summary() -> None:
    from helmsman.bench.models import RunResult
    from helmsman.bench.report import summary_line

    def r(tail: str) -> RunResult:
        return RunResult(command="x", exit_code=1, duration_s=0, tail=tail)

    assert summary_line(r("E assert 1 == 2\n1 failed, 3 passed in 0.1s\nwarning: noise")) == (
        "1 failed, 3 passed in 0.1s"
    )
    assert summary_line(r("/w/T/src/Foo.cs(3,1): error CS0103: x [/w/a.csproj]")).startswith(
        "Foo.cs(3,1): error CS0103"
    )
    assert summary_line(r("something else")) == "something else"
    assert summary_line(None) == ""
