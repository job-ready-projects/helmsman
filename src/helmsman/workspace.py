"""Git operations done by the orchestrator, never by the agent.

The GitHub token is passed to git through GIT_CONFIG_* environment variables,
so it never appears in a command line, in .git/config or in the agent's
environment.
"""

import base64
import os
import subprocess
from pathlib import Path

BOT_NAME = "Helmsman"
BOT_EMAIL = "helmsman@users.noreply.github.com"


class GitFailed(RuntimeError):
    pass


def _auth_env(token: str | None) -> dict[str, str]:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    if token:
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env.update(
            GIT_CONFIG_COUNT="1",
            GIT_CONFIG_KEY_0="http.https://github.com/.extraHeader",
            GIT_CONFIG_VALUE_0=f"Authorization: Basic {basic}",
        )
    return env


def git(repo: Path, *args: str, token: str | None = None, check: bool = True) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        env=_auth_env(token),
        check=False,
        timeout=600,
    )
    if check and proc.returncode != 0:
        # never echo the environment; stderr from git does not contain the header
        raise GitFailed(f"git {args[0]} failed: {proc.stderr.strip()[:500]}")
    return proc.stdout


def clone(url: str, branch: str, dest: Path, token: str | None) -> str:
    """Fresh clone of `branch`; returns its head commit."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not (dest / ".git").exists():
        proc = subprocess.run(
            ["git", "clone", "--quiet", "--branch", branch, url, str(dest)],
            capture_output=True,
            text=True,
            env=_auth_env(token),
            check=False,
            timeout=600,
        )
        if proc.returncode != 0:
            raise GitFailed(f"clone failed: {proc.stderr.strip()[:500]}")
    git(dest, "config", "user.name", BOT_NAME)
    git(dest, "config", "user.email", BOT_EMAIL)
    return git(dest, "rev-parse", "HEAD").strip()


def reset_to(repo: Path, commit: str) -> None:
    """Discard all changes except ignored files (keeps prepared venvs and build caches)."""
    git(repo, "checkout", "--quiet", "--detach", commit)
    git(repo, "reset", "--quiet", "--hard", commit)
    git(repo, "clean", "-fdq")


def changed_files(repo: Path, base: str) -> list[str]:
    tracked = git(repo, "diff", "--name-only", base).splitlines()
    untracked = git(repo, "ls-files", "--others", "--exclude-standard").splitlines()
    return sorted(set(tracked) | set(untracked))


def diff_against(repo: Path, base: str) -> str:
    git(repo, "add", "-A", "--intent-to-add")
    return git(repo, "diff", "--binary", base)


def diffstat(repo: Path, base: str) -> str:
    git(repo, "add", "-A", "--intent-to-add")
    return git(repo, "diff", "--stat", base).strip()


def commit_and_push(repo: Path, branch: str, message: str, token: str | None) -> str:
    git(repo, "checkout", "--quiet", "-B", branch)
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", message)
    git(
        repo,
        "push",
        "--quiet",
        "--force-with-lease",
        "origin",
        f"HEAD:refs/heads/{branch}",
        token=token,
    )
    return git(repo, "rev-parse", "HEAD").strip()
