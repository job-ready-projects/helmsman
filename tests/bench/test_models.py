import pytest
from pydantic import ValidationError

from helmsman.bench.models import RunResult, Task

SHA_A = "a" * 40
SHA_B = "b" * 40


def _task(**overrides: object) -> Task:
    fields: dict[str, object] = {
        "id": "FB-01",
        "title": "t",
        "category": "bug",
        "service": "services/risk-api",
        "language": "python",
        "base_commit": SHA_A,
        "gold_commit": SHA_B,
        "gold_files": ["a.py"],
        "hidden_tests": ["tests/test_a.py"],
    }
    fields.update(overrides)
    return Task.model_validate(fields)


def test_valid_task_round_trips_through_yaml() -> None:
    import yaml

    task = _task()
    assert Task.model_validate(yaml.safe_load(task.dump_yaml())) == task


@pytest.mark.parametrize(
    "overrides",
    [
        {"category": "chore"},
        {"language": "go"},
        {"base_commit": "abc"},
        {"gold_commit": SHA_A},
        {"hidden_tests": []},
        {"gold_files": []},
        {"unexpected": 1},
    ],
)
def test_invalid_tasks_are_rejected(overrides: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        _task(**overrides)


def test_run_result_passed_means_exit_zero() -> None:
    assert RunResult(command="x", exit_code=0, duration_s=0, tail="").passed
    assert not RunResult(command="x", exit_code=1, duration_s=0, tail="").passed
