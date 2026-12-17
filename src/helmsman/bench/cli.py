"""helmsman-bench: extract Fairway-Bench tasks and validate them.

helmsman-bench extract  --repo ../fairway
helmsman-bench validate --repo ../fairway [--only FB-01,FB-02] [--workers 4]
"""

import argparse
import sys
from pathlib import Path

from helmsman.bench.extract import ExtractError, extract
from helmsman.bench.models import BenchConfig, TaskVerdict
from helmsman.bench.report import write_reports
from helmsman.bench.validate import validate_all

BENCH_DIR = Path(__file__).resolve().parents[3] / "evals" / "fairway_bench"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="helmsman-bench")
    parser.add_argument("--bench-dir", type=Path, default=BENCH_DIR)
    sub = parser.add_subparsers(dest="command", required=True)

    ex = sub.add_parser("extract", help="write tasks/<id>/ from Bench-Task commits")
    ex.add_argument("--repo", type=Path, required=True, help="local clone of the target repo")
    ex.add_argument("--ref", default="HEAD")

    va = sub.add_parser("validate", help="check every task: base fails, gold passes")
    va.add_argument("--repo", type=Path, required=True)
    va.add_argument("--only", default="", help="comma-separated task ids")
    va.add_argument("--workers", type=int, default=4)
    va.add_argument("--work-dir", type=Path, default=Path("work/bench"))

    args = parser.parse_args(argv)
    config = BenchConfig.load(args.bench_dir / "bench.yaml")
    tasks_dir = args.bench_dir / "tasks"

    if args.command == "extract":
        try:
            tasks = extract(args.repo, config, tasks_dir, args.ref)
        except ExtractError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"extracted {len(tasks)} tasks into {tasks_dir}")
        return 0

    def progress(v: TaskVerdict) -> None:
        print(f"{v.task_id:6} {'ok ' if v.valid else 'BAD'} {v.reason}", flush=True)

    only = {t.strip() for t in args.only.split(",") if t.strip()} or None
    report = validate_all(
        tasks_dir, args.repo, config, args.work_dir.resolve(), only, args.workers, progress
    )
    md, _ = write_reports(report, args.bench_dir / "reports")
    print(f"{report.valid_count}/{len(report.verdicts)} valid; report: {md}")
    return 0 if report.valid_count == len(report.verdicts) else 1


if __name__ == "__main__":
    raise SystemExit(main())
