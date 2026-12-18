"""The draft PR description: everything a reviewer needs on one page."""

from typing import Any

from helmsman.pipeline.models import ORDER, Step

OK_MARK = "✅"
FAIL_MARK = "❌"


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def render(
    run_id: str,
    issue_ref: str,
    outputs: dict[Step, dict[str, Any]],
    decisions: list[dict[str, Any]],
    usage: dict[str, Any],
    diffstat: str,
) -> str:
    groom = outputs.get(Step.GROOM, {})
    spec = groom.get("spec", {})
    test = outputs.get(Step.TEST, {})
    impl = outputs.get(Step.IMPLEMENT, {})
    out = [
        f"> Draft opened by **Helmsman** run `{run_id}` for {issue_ref}. "
        "A human reviews and merges; the agent never does.",
        "",
        "## Specification",
        "",
        spec.get("summary", "(none)"),
        "",
        "| AC | Given | When | Then | Validated |",
        "|---|---|---|---|---|",
    ]
    for c in spec.get("acceptance_criteria", []):
        out.append(
            f"| {c['id']} | {_cell(c['given'])} | {_cell(c['when'])} | {_cell(c['then'])} "
            "| not yet (AC validation arrives in H2) |"
        )
    questions = spec.get("open_questions") or []
    if questions:
        out += [
            "",
            "**Open questions (recorded, not blocking in H1):**",
            *[f"- {q}" for q in questions],
        ]
    out += [
        "",
        "## Change",
        "",
        impl.get("summary") or "(no summary)",
        "",
        "```",
        diffstat or "(no diff)",
        "```",
        "",
        "## CI checks (run by code, not by the agent)",
        "",
        "| Service | Command | Result |",
        "|---|---|---|",
    ]
    for r in test.get("results", []):
        mark = OK_MARK if r["passed"] else FAIL_MARK
        out.append(f"| `{r['service']}` | `{_cell(r['command'])}` | {mark} {_cell(r['summary'])} |")
    out += [
        "",
        "## Decision record",
        "",
        "| # | Step | Decided by | Rationale |",
        "|---|---|---|---|",
    ]
    for d in decisions:
        n = ORDER.index(Step(d["step"])) + 1
        out.append(f"| {n} | {d['step']} | {d['decided_by']} | {_cell(d['rationale'])} |")
    out += [
        "",
        "## Provenance",
        "",
        f"- Grooming: `{groom.get('model', '?')}` with prompt `{groom.get('prompt', '?')}`",
        f"- Developer prompt: `{impl.get('prompt', '?')}`; "
        f"{impl.get('attempt', '?')} attempt(s), {impl.get('turns', '?')} turns in the last",
    ]
    out += ["", "## Cost", "", "| Role : model | Tokens in | Tokens out |", "|---|---|---|"]
    for key, (tin, tout) in usage.get("by_model", {}).items():
        out.append(f"| `{key}` | {tin:,} | {tout:,} |")
    usd = usage.get("usd", 0)
    out.append("")
    out.append(
        f"Estimated cost: {'$' + format(usd, '.4f') if usd else 'unpriced (free tier)'}; "
        f"{usage.get('calls', 0)} model calls."
    )
    return "\n".join(out) + "\n"
