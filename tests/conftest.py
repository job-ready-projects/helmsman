import subprocess
from pathlib import Path

import pytest

from helmsman.config import Policy


@pytest.fixture
def policy() -> Policy:
    return Policy(
        writable=["services/"],
        denied=[".git/", ".github/", "**/.env", "**/*.pem", "**/*.key"],
        commands=[["uv", "run", "--frozen", "pytest"], ["echo"]],
        command_timeout_seconds=5,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "services" / "api").mkdir(parents=True)
    (root / "services" / "api" / "app.py").write_text("def f():\n    return 1\n")
    (root / "services" / "api" / ".env").write_text("SECRET=1\n")
    (root / "README.md").write_text("# demo\n")
    (root / ".github").mkdir()
    (root / ".github" / "ci.yml").write_text("on: push\n")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
        cwd=root,
        check=True,
    )
    return root
