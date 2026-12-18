"""`helmsman run`, `helmsman resume`, `helmsman show`."""

import argparse
import json
import sys
from pathlib import Path

from helmsman.config import HelmsmanConfig
from helmsman.github import issue_from_file
from helmsman.pipeline.machine import StepCrashed
from helmsman.pipeline.models import Issue
from helmsman.runner import RUNS_DIR, RunResult, default_store, execute, new_run_id


def _print_result(r: RunResult) -> None:
    print(f"run {r.run_id}: {r.status} — {r.reason}")
    print(f"  {r.seconds:.0f}s, {r.usage.get('calls', 0)} model calls, usd {r.usage.get('usd', 0)}")
    for key, (tin, tout) in r.usage.get("by_model", {}).items():
        print(f"  {key}: {tin:,} in / {tout:,} out")
    print(f"  artefacts: {r.run_dir}")


def _show(run_id: str, runs_dir: Path) -> int:
    store = default_store(runs_dir)
    run = store.get_run(run_id)
    if not run:
        print(f"no run {run_id}", file=sys.stderr)
        return 1
    print(f"run {run_id} [{run['status']}] {run['status_reason']}")
    for s in store.steps_for(run_id):
        line = f"{s['step']:<14} #{s['attempt']} {s['status']:<6} {s['decided_by']:<12}"
        print(f"  {line} {s['rationale']}")
    calls = store.tool_calls_for(run_id)
    denied = sum(1 for c in calls if not c["allowed"])
    print(f"  tool calls: {len(calls)} ({denied} denied by policy)")
    print("  usage: " + json.dumps(run["usage"]))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="helmsman")
    parser.add_argument("--runs-dir", type=Path, default=RUNS_DIR)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run the pipeline on one issue")
    run.add_argument(
        "--issue-file",
        type=Path,
        required=True,
        help="markdown issue; first '# ' line is the title",
    )
    run.add_argument("--label", action="append", default=["helmsman"])
    run.add_argument("--ref", default="", help="how to refer to the issue in the PR")
    run.add_argument("--pr-mode", choices=["auto", "local"], default="auto")
    resume = sub.add_parser("resume", help="resume a run after a crash")
    resume.add_argument("run_id")
    show = sub.add_parser("show", help="print a run's decision record")
    show.add_argument("run_id")
    args = parser.parse_args(argv)

    if args.command == "show":
        return _show(args.run_id, args.runs_dir)
    config = HelmsmanConfig.load()
    store = default_store(args.runs_dir)
    if args.command == "run":
        issue = issue_from_file(args.issue_file, sorted(set(args.label)))
        if args.ref:
            issue = issue.model_copy(update={"ref": args.ref})
        kwargs: dict[str, object] = {"pr_mode": args.pr_mode}
        run_id = new_run_id()
        print(f"run {run_id} starting", flush=True)
    else:
        saved = store.get_run(args.run_id)
        if not saved:
            print(f"no run {args.run_id}", file=sys.stderr)
            return 1
        issue = Issue.model_validate(saved["config"]["issue"])
        kwargs = {"pr_mode": saved["config"]["pr_mode"]}
        run_id = args.run_id
    try:
        result = execute(issue, config, store, args.runs_dir, run_id=run_id, **kwargs)  # type: ignore[arg-type]
    except StepCrashed as exc:
        print(f"crashed: {exc}. Resume with: helmsman resume {run_id}", file=sys.stderr)
        return 2
    _print_result(result)
    return 0 if result.status == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
