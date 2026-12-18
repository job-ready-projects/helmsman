"""Developer Agent: a LangGraph loop of model turns and tool calls.

    START -> agent --(tool calls)--> tools --> agent ... --> END
                \\--(finish / no tool call / budget)--> END

The graph only proposes edits. Whether they are any good is decided later by
code: the Test step runs the suite, and a human reviews the draft PR.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from helmsman.agent.tools import ToolExecutor
from helmsman.config import HelmsmanConfig
from helmsman.llm import Usage, invoke_with_fallbacks

SYSTEM = (
    "You are a careful senior software engineer. Use the tools to inspect and change "
    "the repository. Prefer small, verifiable steps."
)


class DevState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    turns: int
    done: bool
    outcome: str
    summary: str


@dataclass(frozen=True)
class DevResult:
    finished: bool
    outcome: str
    summary: str
    turns: int


# Lets tests swap in a fake model: (messages, tools) -> AIMessage
ModelCall = Callable[[list[AnyMessage]], tuple[AIMessage, Any]]


def default_model_call(config: HelmsmanConfig, usage: Usage) -> ModelCall:
    tools = ToolExecutor.schemas()

    def call(messages: list[AnyMessage]) -> tuple[AIMessage, Any]:
        msg, choice = invoke_with_fallbacks(
            config,
            "developer",
            usage,
            call=lambda r: r.invoke(messages),
            build=lambda m: _bind(m, tools),
        )
        usage.add("developer", choice, msg)
        return msg, choice

    return call


def _bind(model: BaseChatModel, tools: list[Any]) -> Any:
    return model.bind_tools(tools)


def run_developer(
    task_prompt: str,
    executor: ToolExecutor,
    config: HelmsmanConfig,
    usage: Usage,
    deadline: float,
    model_call: ModelCall | None = None,
) -> DevResult:
    budgets = config.budgets
    call = model_call or default_model_call(config, usage)

    def agent(state: DevState) -> dict[str, Any]:
        if state["turns"] >= budgets.max_agent_steps:
            return {"done": True, "outcome": "step budget exhausted"}
        if usage.tokens >= budgets.max_tokens:
            return {"done": True, "outcome": "token budget exhausted"}
        if usage.usd >= budgets.max_usd:
            return {"done": True, "outcome": "dollar budget exhausted"}
        if time.monotonic() >= deadline:
            return {"done": True, "outcome": "time budget exhausted"}
        msg, _ = call(state["messages"])
        update: dict[str, Any] = {"messages": [msg], "turns": state["turns"] + 1}
        if not msg.tool_calls:
            update |= {
                "done": True,
                "outcome": "stopped without calling finish",
                "summary": str(msg.content)[:2000],
            }
        return update

    def tools(state: DevState) -> dict[str, Any]:
        last = state["messages"][-1]
        if not isinstance(last, AIMessage):
            raise TypeError("tools node expects the last message to come from the model")
        replies: list[ToolMessage] = []
        update: dict[str, Any] = {}
        for tc in last.tool_calls:
            if tc["name"] == "finish":
                summary = str(tc["args"].get("summary", ""))
                executor.audit("finish", tc["args"], True, "allowed", summary, 0.0)
                replies.append(ToolMessage("ok", tool_call_id=tc["id"] or ""))
                update = {"done": True, "outcome": "finished", "summary": summary}
            else:
                text = executor.run(tc["name"], tc["args"])
                replies.append(ToolMessage(text, tool_call_id=tc["id"] or ""))
        return {"messages": replies, **update}

    def route(state: DevState) -> str:
        return END if state["done"] else "next"

    graph = StateGraph(DevState)
    graph.add_node("agent", agent)
    graph.add_node("tools", tools)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, {END: END, "next": "tools"})
    graph.add_conditional_edges("tools", route, {END: END, "next": "agent"})
    app = graph.compile()

    initial: DevState = {
        "messages": [SystemMessage(SYSTEM), HumanMessage(task_prompt)],
        "turns": 0,
        "done": False,
        "outcome": "",
        "summary": "",
    }
    final = app.invoke(initial, {"recursion_limit": 2 * budgets.max_agent_steps + 10})
    return DevResult(
        final["outcome"] == "finished", final["outcome"], final["summary"], final["turns"]
    )
