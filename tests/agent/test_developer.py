import time
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, AnyMessage, ToolMessage

from helmsman.agent.developer import run_developer
from helmsman.agent.tools import ToolExecutor
from helmsman.config import HelmsmanConfig, Policy
from helmsman.llm import Usage


def scripted(*turns: list[tuple[str, dict[str, Any]]]) -> Any:
    seen: list[list[AnyMessage]] = []

    def call(messages: list[AnyMessage]) -> tuple[AIMessage, Any]:
        seen.append(list(messages))
        calls = turns[len(seen) - 1]
        return AIMessage(
            "",
            tool_calls=[
                {"name": n, "args": a, "id": f"c{len(seen)}{i}"} for i, (n, a) in enumerate(calls)
            ],
        ), None

    call.seen = seen  # type: ignore[attr-defined]
    return call


def executor(repo: Path, policy: Policy, tmp_path: Path) -> ToolExecutor:
    return ToolExecutor(repo, policy, lambda *a: None, tmp_path / "home")


def test_tool_results_go_back_and_finish_ends(repo: Path, policy: Policy, tmp_path: Path) -> None:
    call = scripted(
        [("read_file", {"path": "services/api/app.py"}), ("read_file", {"path": ".git/config"})],
        [("replace_in_file", {"path": "services/api/app.py", "old": "1", "new": "2"})],
        [("finish", {"summary": "done it"})],
    )
    result = run_developer(
        "task",
        executor(repo, policy, tmp_path),
        HelmsmanConfig.load(),
        Usage(),
        time.monotonic() + 30,
        call,
    )
    assert (result.finished, result.summary, result.turns) == (True, "done it", 3)
    second_turn_inputs = call.seen[1]
    tool_replies = [m for m in second_turn_inputs if isinstance(m, ToolMessage)]
    assert "return 1" in str(tool_replies[0].content)
    assert "refused by policy" in str(tool_replies[1].content)
    assert "return 2" in (repo / "services/api/app.py").read_text()


def test_step_budget_stops_a_looping_agent(repo: Path, policy: Policy, tmp_path: Path) -> None:
    config = HelmsmanConfig.load()
    config = config.model_copy(
        update={"budgets": config.budgets.model_copy(update={"max_agent_steps": 3})}
    )
    turn: list[tuple[str, dict[str, Any]]] = [("list_files", {})]
    call = scripted(*[turn] * 10)
    result = run_developer(
        "task", executor(repo, policy, tmp_path), config, Usage(), time.monotonic() + 30, call
    )
    assert (result.finished, result.outcome, result.turns) == (False, "step budget exhausted", 3)


def test_time_budget(repo: Path, policy: Policy, tmp_path: Path) -> None:
    call = scripted([("list_files", {})])
    result = run_developer(
        "t",
        executor(repo, policy, tmp_path),
        HelmsmanConfig.load(),
        Usage(),
        time.monotonic() - 1,
        call,
    )
    assert result.outcome == "time budget exhausted"


def test_reply_without_tool_calls_ends_unfinished(
    repo: Path, policy: Policy, tmp_path: Path
) -> None:
    def call(messages: list[AnyMessage]) -> tuple[AIMessage, Any]:
        return AIMessage("I think I'm done"), None

    result = run_developer(
        "t",
        executor(repo, policy, tmp_path),
        HelmsmanConfig.load(),
        Usage(),
        time.monotonic() + 30,
        call,
    )
    assert (result.finished, result.outcome) == (False, "stopped without calling finish")
