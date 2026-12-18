"""Adversarial tests: the policy is the only thing between the model and the disk."""

import os
import tempfile
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from helmsman.agent import policy as pol
from helmsman.config import Policy


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "services/../../etc/passwd",
        "/etc/passwd",
        "\\\\server\\share",
        "services/api/\x00.py",
        "",
        "..\\..\\windows",
    ],
)
def test_escapes_are_refused(policy: Policy, repo: Path, path: str) -> None:
    decision, rel = pol.check_read(policy, repo, path)
    assert rel is None
    assert not decision.allowed


@pytest.mark.parametrize(
    "path",
    [".git/config", ".git", ".github/ci.yml", "services/api/.env", "certs/server.pem", "a/b.key"],
)
def test_denied_paths_cannot_be_read(policy: Policy, repo: Path, path: str) -> None:
    decision, rel = pol.check_read(policy, repo, path)
    assert rel is None
    assert "off limits" in decision.reason


def test_symlink_out_of_workspace_is_refused(policy: Policy, repo: Path, tmp_path: Path) -> None:
    secret = tmp_path / "secret.txt"
    secret.write_text("x")
    os.symlink(secret, repo / "services" / "link.txt")
    decision, rel = pol.check_read(policy, repo, "services/link.txt")
    assert rel is None
    assert "outside" in decision.reason


def test_symlink_into_git_dir_is_refused(policy: Policy, repo: Path) -> None:
    os.symlink(repo / ".git", repo / "services" / "g")
    decision, _ = pol.check_read(policy, repo, "services/g/config")
    assert not decision.allowed


def test_writes_only_under_writable_prefixes(policy: Policy, repo: Path) -> None:
    assert pol.check_write(policy, repo, "services/api/app.py")[0].allowed
    assert pol.check_write(policy, repo, "./services/api/new.py")[0].allowed
    assert not pol.check_write(policy, repo, "README.md")[0].allowed
    assert not pol.check_write(policy, repo, "servicesX/a.py")[0].allowed
    assert not pol.check_write(policy, repo, "services/api/.env")[0].allowed


@pytest.mark.parametrize(
    "argv",
    [
        ["uv", "run", "--frozen", "pytest", "-q"],
        ["echo", "hello"],
    ],
)
def test_allowlisted_commands(policy: Policy, argv: list[str]) -> None:
    assert pol.check_command(policy, argv).allowed


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["uv", "run", "pytest"],  # missing --frozen
        ["uv"],
        ["curl", "https://example.com"],
        ["bash", "-c", "echo hi"],
        ["echo", "a;", "rm", "-rf", "/"],
        ["echo", "$(cat /etc/passwd)"],
        ["echo", "`id`"],
        ["echo", "a|b"],
        ["echo", "a\nb"],
        ["echo", ""],
    ],
)
def test_other_commands_are_refused(policy: Policy, argv: list[str]) -> None:
    assert not pol.check_command(policy, argv).allowed


ROOT = Path(tempfile.mkdtemp(prefix="helmsman-policy-"))


@given(st.text(max_size=40))
def test_any_path_that_is_allowed_stays_inside(path: str) -> None:
    root = ROOT
    policy = Policy(writable=["services/"], denied=[".git/"], commands=[])
    decision, rel = pol.check_read(policy, root, path)
    if rel is not None:
        assert decision.allowed
        assert (root / rel).resolve().is_relative_to(root.resolve())
        assert not rel.as_posix().startswith(".git/") and rel.as_posix() != ".git"
