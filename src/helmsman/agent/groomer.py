"""Grooming: one structured model call turns an issue into a testable spec."""

from typing import Any

from helmsman.config import HelmsmanConfig
from helmsman.llm import Usage, invoke_with_fallbacks
from helmsman.pipeline.models import GroomingResult, Issue, grooming_problems
from helmsman.prompts import Prompt


class GroomingFailed(RuntimeError):
    pass


def render_issue(issue: Issue) -> str:
    return f"Title: {issue.title}\n\n{issue.body}"


def groom(
    issue: Issue,
    file_list: str,
    prompt: Prompt,
    config: HelmsmanConfig,
    usage: Usage,
    attempts: int = 2,
) -> tuple[GroomingResult, str]:
    """Returns the validated spec and the model that produced it. Retries once,
    telling the model what the checks rejected."""
    system = prompt.render(file_list=file_list)
    feedback = ""
    for _ in range(attempts):
        messages: list[Any] = [
            ("system", system),
            ("human", f"<issue>\n{render_issue(issue)}\n</issue>{feedback}"),
        ]
        raw, choice = invoke_with_fallbacks(
            config,
            "groomer",
            usage,
            call=lambda r, msgs=messages: r.invoke(msgs),
            build=lambda m: m.with_structured_output(
                GroomingResult, method="json_schema", include_raw=True
            ),
        )
        usage.add("groomer", choice, raw["raw"])
        parsed = raw.get("parsed")
        if parsed is None:
            feedback = (
                f"\n\nYour previous answer did not match the schema: {raw.get('parsing_error')}"
            )
            continue
        problems = grooming_problems(parsed)
        if not problems:
            return parsed, f"{choice.provider}/{choice.model}"
        feedback = "\n\nYour previous answer was rejected: " + "; ".join(problems)
    raise GroomingFailed(feedback.strip() or "no valid specification")
