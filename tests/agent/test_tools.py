from pathlib import Path
from typing import Any

import pytest

from helmsman.agent.tools import ToolExecutor, agent_env
from helmsman.config import Policy

Calls = list[tuple[str, dict[str, Any], bool, str]]


@pytest.fixture
def audited(policy: Policy, repo: Path, tmp_path: Path) -> tuple[ToolExecutor, Calls]:
    calls: Calls = []

    def audit(tool: str, args: dict[str, Any], ok: bool, reason: str, text: str, ms: float) -> None:
        calls.append((tool, args, ok, reason))

    return ToolExecutor(repo, policy, audit, tmp_path / "home"), calls


def test_every_call_is_audited_allowed_or_not(audited: tuple[ToolExecutor, Calls]) -> None:
    ex, calls = audited
    ex.run("read_file", {"path": "README.md"})
    ex.run("read_file", {"path": ".git/config"})
    ex.run("no_such_tool", {})
    bad_args = ex.run("read_file", {"wrong": 1})
    assert [c[2] for c in calls] == [True, False, False, True]  # bad args: not a policy denial
    assert bad_args.startswith("ERROR")


def test_read_and_list(audited: tuple[ToolExecutor, Calls]) -> None:
    ex, _ = audited
    assert "return 1" in ex.run("read_file", {"path": "services/api/app.py"})
    listing = ex.run("list_files", {"directory": "."})
    assert "services/api/app.py" in listing
    assert ".env" not in listing
    assert ".github" not in listing


def test_search_uses_git_grep(audited: tuple[ToolExecutor, Calls]) -> None:
    ex, _ = audited
    assert "services/api/app.py" in ex.run("search", {"pattern": "def f"})


def test_write_and_replace(audited: tuple[ToolExecutor, Calls], repo: Path) -> None:
    ex, _ = audited
    assert "wrote" in ex.run("write_file", {"path": "services/api/new.py", "content": "x = 1\n"})
    assert (repo / "services/api/new.py").read_text() == "x = 1\n"
    out = ex.run("replace_in_file", {"path": "services/api/app.py", "old": "1", "new": "2"})
    assert "edited" in out
    assert "return 2" in (repo / "services/api/app.py").read_text()


def test_replace_needs_exactly_one_match(audited: tuple[ToolExecutor, Calls], repo: Path) -> None:
    ex, _ = audited
    (repo / "services/api/dup.py").write_text("a\na\n")
    out = ex.run("replace_in_file", {"path": "services/api/dup.py", "old": "a", "new": "b"})
    assert "exactly once" in out
    assert (repo / "services/api/dup.py").read_text() == "a\na\n"


def test_writes_outside_policy_change_nothing(
    audited: tuple[ToolExecutor, Calls], repo: Path
) -> None:
    ex, _ = audited
    for path in ["README.md", ".github/ci.yml", "../evil.py", str(repo.parent / "abs.py")]:
        out = ex.run("write_file", {"path": path, "content": "pwned"})
        assert out.startswith("ERROR: refused by policy")
    assert (repo / "README.md").read_text() == "# demo\n"
    assert not (repo.parent / "evil.py").exists()


def test_commands_run_without_secrets(
    audited: tuple[ToolExecutor, Calls], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("HELMSMAN_GITHUB_TOKEN", "ghp_secret")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy")
    env = agent_env(tmp_path / "h")
    assert "HELMSMAN_GITHUB_TOKEN" not in env
    assert not any("PROXY" in k.upper() for k in env)
    ex, _ = audited
    assert "exit code 0" in ex.run("run_command", {"argv": ["echo", "hi"]})
    assert "refused" in ex.run("run_command", {"argv": ["env"]})
    assert "refused" in ex.run("run_command", {"argv": ["echo", "hi"], "cwd": "../"})


def test_json_encoded_argv_is_decoded_then_checked(audited: tuple[ToolExecutor, Calls]) -> None:
    ex, calls = audited
    assert "exit code 0" in ex.run("run_command", {"argv": '["echo", "hi"]'})
    assert "refused" in ex.run("run_command", {"argv": '["bash", "-c", "id"]'})
    assert ex.run("run_command", {"argv": "echo hi"}).startswith("ERROR")
    assert [c[2] for c in calls] == [True, False, True]
