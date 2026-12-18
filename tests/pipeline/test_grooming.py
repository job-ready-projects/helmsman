from typing import Any

import pytest
from langchain_core.messages import AIMessage

from helmsman.agent import groomer
from helmsman.config import HelmsmanConfig
from helmsman.llm import Usage
from helmsman.pipeline.models import Criterion, GroomingResult, Issue, grooming_problems
from helmsman.prompts import load_prompt


def spec(ids: list[str], then: str = "x", summary: str = "s") -> GroomingResult:
    return GroomingResult(
        summary=summary,
        acceptance_criteria=[Criterion(id=i, given="g", when="w", then=then) for i in ids],
        in_scope=[],
        out_of_scope=[],
        open_questions=[],
        risk_hint="low",
    )


def test_good_spec_has_no_problems() -> None:
    assert grooming_problems(spec(["AC1", "AC2"])) == []


@pytest.mark.parametrize(
    ("result", "fragment"),
    [
        (spec([]), "1 to 6"),
        (spec([f"AC{i}" for i in range(1, 8)]), "1 to 6"),
        (spec(["AC2", "AC1"]), "in order"),
        (spec(["AC1"], then=" "), "empty Given"),
        (spec(["AC1"], summary=""), "summary"),
    ],
)
def test_bad_specs_are_caught(result: GroomingResult, fragment: str) -> None:
    assert any(fragment in p for p in grooming_problems(result))


def test_groom_retries_once_with_feedback(monkeypatch: pytest.MonkeyPatch) -> None:
    replies = [spec(["AC2"]), spec(["AC1"])]
    seen: list[Any] = []

    def fake(config: Any, role: str, usage: Usage, call: Any, build: Any) -> Any:
        class Runnable:
            def invoke(self, messages: Any) -> Any:
                seen.append(messages)
                return {"parsed": replies.pop(0), "raw": AIMessage(""), "parsing_error": None}

        result = call(Runnable())
        return result, HelmsmanConfig.load().role("groomer")

    monkeypatch.setattr(groomer, "invoke_with_fallbacks", fake)
    issue = Issue(ref="x", title="t", body="b", labels=["helmsman"])
    result, _ = groomer.groom(issue, "a.py", load_prompt("groomer"), HelmsmanConfig.load(), Usage())
    assert result.acceptance_criteria[0].id == "AC1"
    assert len(seen) == 2
    assert "AC1..AC1" in seen[1][-1][1]  # the retry carries the rejection reason
    assert "AC1..AC1" not in seen[0][-1][1]
