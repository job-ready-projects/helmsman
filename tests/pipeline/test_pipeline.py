"""The whole pipeline against a local git remote, with fake models: proves the
wiring, the test->implement loop, the policy re-check and the PR record."""

import subprocess
import sys
import time
from pathlib import Path

import pytest

from helmsman.agent.developer import DevResult
from helmsman.agent.tools import ToolExecutor
from helmsman.config import HelmsmanConfig
from helmsman.github import LocalPullRequestDraft
from helmsman.llm import Usage
from helmsman.pipeline.machine import StateMachine
from helmsman.pipeline.models import Criterion, GroomingResult, Issue, Step
from helmsman.pipeline.steps import Pipeline
from helmsman.prompts import load_prompt
from helmsman.store import RunStore

CHECK = "import sys; sys.exit(0 if 'return 2' in open('api/app.py').read() else 1)"


def sh(cwd: Path, *args: str) -> str:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def remote(tmp_path: Path) -> Path:
    work = tmp_path / "seed"
    (work / "services" / "api").mkdir(parents=True)
    (work / "services" / "api" / "app.py").write_text("def f():\n    return 1\n")
    (work / "README.md").write_text("# demo\n")
    sh(work.parent, "git", "init", "-q", "-b", "main", str(work))
    sh(work, "git", "add", "-A")
    sh(work, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    bare = tmp_path / "remote.git"
    sh(tmp_path, "git", "clone", "-q", "--bare", str(work), str(bare))
    return bare


def make_config(remote: Path) -> HelmsmanConfig:
    base = HelmsmanConfig.load()
    target = base.target.model_copy(
        update={
            "repo_url": str(remote),
            "setup": {},
            "tests": {"services": [[sys.executable, "-c", CHECK], [sys.executable, "-c", "pass"]]},
        }
    )
    return base.model_copy(update={"target": target})


SPEC = GroomingResult(
    summary="f should return 2",
    acceptance_criteria=[Criterion(id="AC1", given="f", when="called", then="returns 2")],
    in_scope=["services/api"],
    out_of_scope=[],
    open_questions=["is 2 final?"],
    risk_hint="low",
)


def build(tmp_path: Path, remote: Path, develop: object) -> tuple[Pipeline, RunStore]:
    store = RunStore(f"sqlite:///{tmp_path / 'h.db'}")
    store.create_run("r1", "demo#1", str(remote), {})
    config = make_config(remote)
    pipeline = Pipeline(
        run_id="r1",
        issue=Issue(
            ref="demo#1",
            title="f returns the wrong value",
            body="It returns 1.",
            labels=["helmsman"],
        ),
        config=config,
        store=store,
        run_dir=tmp_path / "run",
        prompts={"groomer": load_prompt("groomer"), "developer": load_prompt("developer")},
        usage=Usage(),
        deadline=time.monotonic() + 60,
        pr_sink=LocalPullRequestDraft("https://github.com/o/r.git", tmp_path / "run"),
        groom_fn=lambda issue, files: (SPEC, "fake/groomer"),
        develop_fn=develop,  # type: ignore[arg-type]
    )
    return pipeline, store


def test_issue_to_draft_pr_with_one_retry(tmp_path: Path, remote: Path) -> None:
    prompts: list[str] = []

    def develop(prompt: str, ex: ToolExecutor) -> DevResult:
        prompts.append(prompt)
        # the first attempt is wrong; the retry starts from it
        old, new = ("return 1", "return 3") if len(prompts) == 1 else ("return 3", "return 2")
        ex.run("replace_in_file", {"path": "services/api/app.py", "old": old, "new": new})
        return DevResult(True, "finished", f"changed {old} to {new}", 2)

    pipeline, store = build(tmp_path, remote, develop)
    status, reason = StateMachine(store, "r1", pipeline.handlers()).run()
    assert (status, reason) == ("done", "all steps complete")

    steps = [(r["step"], r["status"]) for r in store.steps_for("r1")]
    assert steps.count(("implement", "done")) == 2
    assert steps[-1] == ("open_pr", "done")
    assert "<previous_attempt>" not in prompts[0]
    assert "<previous_attempt>" in prompts[1]
    assert "1 file(s) changed" in prompts[1]
    assert "$ " in prompts[1]  # names the failing command
    assert "1 file(s) changed" in prompts[1]
    assert "$ " in prompts[1]  # names the failing command

    # pushed branch holds exactly the fix, the base is untouched
    assert "return 2" in sh(remote, "git", "show", "helmsman/r1:services/api/app.py")
    assert "return 1" in sh(remote, "git", "show", "main:services/api/app.py")

    body = (tmp_path / "run" / "pr.md").read_text()
    for needle in ["AC1", "is 2 final?", "| test | code |", "pass-through", "fake"]:
        assert needle in body, needle
    calls = store.tool_calls_for("r1")
    assert {c["attempt"] for c in calls} == {1, 2}


def test_tests_failing_every_time_stops_the_run(tmp_path: Path, remote: Path) -> None:
    def develop(prompt: str, ex: ToolExecutor) -> DevResult:
        ex.run(
            "replace_in_file", {"path": "services/api/app.py", "old": "return 1", "new": "return 9"}
        )
        return DevResult(True, "finished", "wrong", 1)

    pipeline, store = build(tmp_path, remote, develop)
    status, reason = StateMachine(store, "r1", pipeline.handlers()).run()
    assert status == "stop"
    assert "still failing" in reason
    assert "helmsman/r1" not in sh(remote, "git", "branch")


def test_no_change_fails_the_run(tmp_path: Path, remote: Path) -> None:
    pipeline, store = build(tmp_path, remote, lambda p, ex: DevResult(False, "gave up", "", 3))
    status, reason = StateMachine(store, "r1", pipeline.handlers()).run()
    assert status == "failed"
    assert "without changing anything" in reason


def test_unlabelled_issue_stops_at_intake(tmp_path: Path, remote: Path) -> None:
    pipeline, store = build(tmp_path, remote, lambda p, ex: DevResult(True, "", "", 0))
    pipeline.issue = pipeline.issue.model_copy(update={"labels": []})
    assert StateMachine(store, "r1", pipeline.handlers()).run()[0] == "stop"
    assert [r["step"] for r in store.steps_for("r1")] == [Step.INTAKE.value]


def test_open_pr_rechecks_the_write_policy(tmp_path: Path, remote: Path) -> None:
    """Even if a file outside the policy changes (say, a test command wrote it),
    nothing is pushed."""

    def develop(prompt: str, ex: ToolExecutor) -> DevResult:
        ex.run(
            "replace_in_file", {"path": "services/api/app.py", "old": "return 1", "new": "return 2"}
        )
        (ex.root / "README.md").write_text("changed behind the policy's back\n")
        return DevResult(True, "finished", "", 1)

    pipeline, store = build(tmp_path, remote, develop)
    status, reason = StateMachine(store, "r1", pipeline.handlers()).run()
    assert status == "stop"
    assert "README.md" in reason
    assert "helmsman/r1" not in sh(remote, "git", "branch")
