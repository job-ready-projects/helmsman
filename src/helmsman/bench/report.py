"""Render a ValidationReport as Markdown for humans and JSON for machines."""

import re
from collections import Counter
from pathlib import Path

from helmsman.bench.models import RunResult, ValidationReport

# pytest's final summary, dotnet test's result line, or a compiler error.
_SUMMARY = re.compile(r"\d+ (failed|passed|errors?)\b|Failed!|Passed!|error CS\d+")


def summary_line(result: RunResult | None, width: int = 70) -> str:
    """The line that says why a run failed or passed, falling back to the last line."""
    if result is None:
        return ""
    lines = [line.strip() for line in result.tail.splitlines() if line.strip()]
    matches = [line for line in lines if _SUMMARY.search(line)]
    text = (matches or lines or [""])[-1]
    text = re.sub(r"^\S*/(?=[^/\s]+\.cs\(\d+)", "", text)  # drop workspace paths
    text = text.replace("|", "\\|")
    return text if len(text) <= width else text[: width - 1] + "…"


def _mark(result: RunResult | None, *, want_pass: bool) -> str:
    if result is None:
        return "–"
    ok = result.passed == want_pass
    return ("✅ " if ok else "❌ ") + ("pass" if result.passed else "fail")


def render_markdown(report: ValidationReport) -> str:
    total = len(report.verdicts)
    out = [
        "# Fairway-Bench validation report",
        "",
        f"- Generated: {report.generated_at:%Y-%m-%d %H:%M} UTC",
        f"- Fairway commit: `{report.repo_head}`",
        f"- **{report.valid_count} of {total} tasks valid**: hidden tests fail at the base "
        "commit, and pass, together with the full suite, once the gold patch is applied.",
        "",
        "## By category and language",
        "",
        "| Category | Python | C# | Total | Valid |",
        "|---|---|---|---|---|",
    ]
    by = Counter((v.category.value, v.language) for v in report.verdicts)
    valid = Counter(v.category.value for v in report.verdicts if v.valid)
    for cat in ("bug", "feature", "refactor", "security"):
        py, cs = by[(cat, "python")], by[(cat, "csharp")]
        out.append(f"| {cat} | {py} | {cs} | {py + cs} | {valid[cat]} |")
    langs = Counter(v.language for v in report.verdicts)
    out.append(
        f"| **all** | {langs['python']} | {langs['csharp']} | {total} | {report.valid_count} |"
    )
    out += [
        "",
        "## Tasks",
        "",
        "| Task | Category | Lang | Base: hidden tests | Gold: hidden | Gold: full suite "
        "| Valid | Why the base fails |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for v in report.verdicts:
        out.append(
            f"| {v.task_id} | {v.category.value} | {v.language} "
            f"| {_mark(v.base_hidden, want_pass=False)} "
            f"| {_mark(v.gold_hidden, want_pass=True)} "
            f"| {_mark(v.gold_full, want_pass=True)} "
            f"| {'yes' if v.valid else '**no**: ' + v.reason} "
            f"| `{summary_line(v.base_hidden)}` |"
        )
    return "\n".join(out) + "\n"


def write_reports(report: ValidationReport, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / "validation.md"
    js = out_dir / "validation.json"
    md.write_text(render_markdown(report))
    js.write_text(report.model_dump_json(indent=2) + "\n")
    return md, js
