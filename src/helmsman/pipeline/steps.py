"""The twelve step handlers. Each records who decided (code, model, search or
pass-through) and why. Steps that arrive in later milestones are explicit
pass-throughs, so the record never pretends a gate ran."""

import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from helmsman import workspace as ws
from helmsman.agent import policy as pol
from helmsman.agent.developer import DevResult, run_developer
from helmsman.agent.groomer import GroomingFailed, groom, render_issue
from helmsman.agent.tools import ToolExecutor, agent_env, tail
from helmsman.config import HelmsmanConfig
from helmsman.github import PullRequestSink
from helmsman.llm import ModelUnavailable, Usage
from helmsman.pipeline import pr_body
from helmsman.pipeline.machine import Handler, Progress
from helmsman.pipeline.models import GroomingResult, Issue, Outcome, Step
from helmsman.prompts import Prompt
from helmsman.store import RunStore

TRIGGER_LABEL = "helmsman"
MAX_TITLE = 200
MAX_BODY = 20_000
MAX_FILES_IN_PROMPT = 400

GroomFn = Callable[[Issue, str], tuple[GroomingResult, str]]
DevelopFn = Callable[[str, ToolExecutor], DevResult]


@dataclass
class Pipeline:
    run_id: str
    issue: Issue
    config: HelmsmanConfig
    store: RunStore
    run_dir: Path
    prompts: dict[str, Prompt]
    usage: Usage
    deadline: float
    pr_sink: PullRequestSink
    github_token: str | None = None
    groom_fn: GroomFn | None = None
    develop_fn: DevelopFn | None = None
    pr_mode_note: Callable[[], str] = field(default=lambda: "")

    @property
    def repo(self) -> Path:
        return self.run_dir / "repo"

    def handlers(self) -> dict[Step, Handler]:
        table: dict[Step, Handler] = {
            Step.INTAKE: self.intake,
            Step.RETRIEVE: self.retrieve,
            Step.GROOM: self.groom,
            Step.CLARIFY: self.clarify,
            Step.RISK: self.risk,
            Step.PLAN: self.plan,
            Step.APPROVAL: self.approval,
            Step.IMPLEMENT: self.implement,
            Step.TEST: self.test,
            Step.SECURITY: self.security,
            Step.AC_VALIDATION: self.ac_validation,
            Step.OPEN_PR: self.open_pr,
        }
        return {step: self._saving_usage(h) for step, h in table.items()}

    def _saving_usage(self, handler: Handler) -> Handler:
        def wrapped(progress: Progress) -> Outcome:
            try:
                return handler(progress)
            finally:
                self.store.save_usage(self.run_id, self.usage.to_dict())

        return wrapped

    # 1 ----------------------------------------------------------------------
    def intake(self, p: Progress) -> Outcome:
        i = self.issue
        problems = []
        if TRIGGER_LABEL not in i.labels:
            problems.append(f"issue is not labelled '{TRIGGER_LABEL}'")
        if not i.title.strip() or len(i.title) > MAX_TITLE:
            problems.append(f"title must be 1 to {MAX_TITLE} characters")
        if len(i.body) > MAX_BODY:
            problems.append(f"body longer than {MAX_BODY} characters")
        out = {"ref": i.ref, "title": i.title, "labels": i.labels, "body_chars": len(i.body)}
        if problems:
            return Outcome("stop", "code", "; ".join(problems), out)
        return Outcome(
            "done", "code", "labelled, within size limits; text treated as untrusted", out
        )

    # 2 ----------------------------------------------------------------------
    def retrieve(self, p: Progress) -> Outcome:
        target = self.config.target
        try:
            base = ws.clone(target.repo_url, target.base_branch, self.repo, self.github_token)
            ws.reset_to(self.repo, base)
        except ws.GitFailed as exc:
            return Outcome("failed", "code", str(exc))
        setup = {}
        for service, cmd in target.setup.items():
            if (self.repo / service).is_dir():
                proc = subprocess.run(
                    cmd,
                    cwd=self.repo / service,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=900,
                )
                setup[service] = proc.returncode == 0
                if proc.returncode != 0:
                    return Outcome(
                        "failed",
                        "code",
                        f"setup of {service} failed: {tail(proc.stderr, 400)}",
                        {"setup": setup},
                    )
        files = [
            f
            for f in ws.git(self.repo, "ls-files").splitlines()
            if pol.check_read(self.config.policy, self.repo, f)[1] is not None
        ]
        return Outcome(
            "done",
            "code",
            "H1: repository file list only; hybrid code search arrives in H3",
            {
                "base_sha": base,
                "file_count": len(files),
                "files": files[:MAX_FILES_IN_PROMPT],
                "setup": setup,
            },
        )

    # 3 ----------------------------------------------------------------------
    def groom(self, p: Progress) -> Outcome:
        files = "\n".join(p.outputs[Step.RETRIEVE]["files"])
        try:
            if self.groom_fn:
                spec, model = self.groom_fn(self.issue, files)
            else:
                spec, model = groom(
                    self.issue, files, self.prompts["groomer"], self.config, self.usage
                )
        except (GroomingFailed, ModelUnavailable) as exc:
            return Outcome("failed", "model", f"no valid specification: {str(exc)[:500]}")
        return Outcome(
            "done",
            "model",
            f"{len(spec.acceptance_criteria)} criteria, risk hint {spec.risk_hint}; "
            "schema and ids checked by code",
            {"spec": spec.model_dump(), "model": model, "prompt": self.prompts["groomer"].ref},
        )

    # 4-7 ------------------------------------------------------------------
    def clarify(self, p: Progress) -> Outcome:
        questions = p.outputs[Step.GROOM]["spec"]["open_questions"]
        if not questions:
            return Outcome("done", "code", "no open questions")
        return Outcome(
            "done",
            "pass-through",
            f"H1: {len(questions)} open question(s) recorded, not blocking; "
            "the gate is enforced from H2",
            {"open_questions": questions},
        )

    def risk(self, p: Progress) -> Outcome:
        hint = p.outputs[Step.GROOM]["spec"]["risk_hint"]
        return Outcome(
            "done",
            "pass-through",
            f"H1: model hint '{hint}' recorded; rules-based classification arrives in H2",
        )

    def plan(self, p: Progress) -> Outcome:
        return Outcome(
            "done",
            "pass-through",
            "H1: the Developer Agent plans inside step 8; the checked plan step arrives in H2",
        )

    def approval(self, p: Progress) -> Outcome:
        return Outcome(
            "done",
            "pass-through",
            "H1 sandbox: no plan approval; the draft PR is the human checkpoint. "
            "CODEOWNER approval arrives in H2",
        )

    # 8 ----------------------------------------------------------------------
    def implement(self, p: Progress) -> Outcome:
        base = p.outputs[Step.RETRIEVE]["base_sha"]
        attempt = p.attempts[Step.IMPLEMENT] + 1
        feedback = ""
        last_test = p.outputs.get(Step.TEST)
        if attempt == 1 or not last_test or last_test.get("passed", True):
            ws.reset_to(self.repo, base)
        else:
            # A retry continues from the previous attempt's changes: most failures are
            # small (a lint error, one test), and starting over costs a full attempt.
            feedback = (
                "\n<previous_attempt>\nYour previous attempt is still in the workspace "
                f"({len(ws.changed_files(self.repo, base))} file(s) changed) but failed "
                "these CI checks. Fix them, keeping what already works:\n"
                f"{last_test.get('feedback', '')}\n</previous_attempt>"
            )
        spec = GroomingResult.model_validate(p.outputs[Step.GROOM]["spec"])
        prompt = self.prompts["developer"].render(
            issue=render_issue(self.issue),
            specification=spec.model_dump_json(indent=2),
            feedback=feedback,
        )

        def audit(
            tool: str, args: dict[str, Any], allowed: bool, reason: str, result: str, ms: float
        ) -> None:
            self.store.append_tool_call(
                self.run_id, Step.IMPLEMENT.value, attempt, tool, args, allowed, reason, result, ms
            )

        executor = ToolExecutor(self.repo, self.config.policy, audit, self.run_dir / "agent-home")
        try:
            if self.develop_fn:
                result = self.develop_fn(prompt, executor)
            else:
                result = run_developer(prompt, executor, self.config, self.usage, self.deadline)
        except ModelUnavailable as exc:
            return Outcome("failed", "model", f"no model available: {str(exc)[:500]}")
        changed = ws.changed_files(self.repo, base)
        out = {
            "attempt": attempt,
            "outcome": result.outcome,
            "summary": result.summary,
            "turns": result.turns,
            "changed_files": changed,
            "diffstat": ws.diffstat(self.repo, base),
            "prompt": self.prompts["developer"].ref,
        }
        if not changed:
            return Outcome(
                "failed",
                "model",
                f"agent {result.outcome} after {result.turns} turns without changing anything",
                out,
            )
        return Outcome(
            "done",
            "model",
            f"agent {result.outcome} after {result.turns} turns; {len(changed)} file(s) changed",
            out,
        )

    # 9 ----------------------------------------------------------------------
    def test(self, p: Progress) -> Outcome:
        changed = p.outputs[Step.IMPLEMENT]["changed_files"]
        services = [
            s for s in self.config.target.tests if any(f.startswith(s + "/") for f in changed)
        ]
        if not services:
            return Outcome("failed", "code", "the change touches no service with tests")
        env = agent_env(self.run_dir / "agent-home")
        results = []
        for service in services:
            for cmd in self.config.target.tests[service]:
                results.append(self._check(service, cmd, env))
        passed = all(r["passed"] for r in results)
        out: dict[str, Any] = {"passed": passed, "results": results}
        if passed:
            return Outcome(
                "done", "code", f"{len(results)} CI checks pass in {', '.join(services)}", out
            )
        out["feedback"] = "\n\n".join(
            f"$ {r['command']}\n{r['output_tail']}" for r in results if not r["passed"]
        )
        attempts = p.attempts[Step.IMPLEMENT]
        limit = self.config.budgets.max_test_loops
        if attempts < limit:
            return Outcome(
                "done",
                "code",
                f"CI checks failed; back to implement (attempt {attempts + 1} of {limit})",
                out,
                goto=Step.IMPLEMENT,
            )
        return Outcome(
            "stop", "code", f"CI checks still failing after {attempts} implement attempts", out
        )

    def _check(self, service: str, cmd: list[str], env: dict[str, str]) -> dict[str, Any]:
        start = time.monotonic()
        proc = subprocess.run(
            cmd,
            cwd=self.repo / service,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
            timeout=900,
        )
        lines = [ln for ln in proc.stdout.strip().splitlines() if ln.strip()]
        return {
            "service": service,
            "command": " ".join(cmd),
            "passed": proc.returncode == 0,
            "summary": lines[-1][:200] if lines else "",
            "output_tail": tail(proc.stdout, 3000),
            "seconds": round(time.monotonic() - start, 1),
        }

    # 10-11 ------------------------------------------------------------------
    def security(self, p: Progress) -> Outcome:
        return Outcome("done", "pass-through", "H1: SAST tools and security triage arrive in H2")

    def ac_validation(self, p: Progress) -> Outcome:
        return Outcome("done", "pass-through", "H1: per-criterion validation arrives in H2")

    # 12 ---------------------------------------------------------------------
    def open_pr(self, p: Progress) -> Outcome:
        base = p.outputs[Step.RETRIEVE]["base_sha"]
        changed = ws.changed_files(self.repo, base)
        blocked = [
            f for f in changed if pol.check_write(self.config.policy, self.repo, f)[1] is None
        ]
        if blocked:
            return Outcome(
                "stop", "code", f"change touches files outside the write policy: {blocked}"
            )
        (self.run_dir / "agent.patch").write_text(ws.diff_against(self.repo, base))
        diffstat = ws.diffstat(self.repo, base)
        branch = f"helmsman/{self.run_id}"
        try:
            commit = ws.commit_and_push(
                self.repo,
                branch,
                f"{self.issue.title}\n\nHelmsman run {self.run_id}\nIssue: {self.issue.ref}",
                self.github_token,
            )
        except ws.GitFailed as exc:
            return Outcome("failed", "code", f"push failed: {exc}")
        decisions = [
            {"step": r["step"], "decided_by": r["decided_by"], "rationale": r["rationale"]}
            for r in self.store.steps_for(self.run_id)
        ]
        decisions.append(
            {
                "step": Step.OPEN_PR.value,
                "decided_by": "code",
                "rationale": "files within policy; pushed by the orchestrator",
            }
        )
        body = pr_body.render(
            self.run_id, self.issue.ref, p.outputs, decisions, self.usage.to_dict(), diffstat
        )
        url = self.pr_sink.open_draft(
            branch, self.config.target.base_branch, f"[Helmsman] {self.issue.title}", body
        )
        note = self.pr_mode_note()
        return Outcome(
            "done",
            "code",
            "draft PR opened"
            if not note
            else f"branch pushed; GitHub API unavailable ({note}), PR body written locally",
            {"branch": branch, "commit": commit, "url": url},
        )
