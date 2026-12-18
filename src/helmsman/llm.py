"""Provider-neutral chat models and usage accounting.

Every provider is reached through its OpenAI-compatible endpoint, so one client
covers Google, NVIDIA, Anthropic and OpenAI. Keys come from environment
variables; when a variable is unset the placeholder lets a network proxy inject
the real key (cloud sessions), and the call fails with 401 otherwise.
"""

import os
from dataclasses import dataclass, field
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from helmsman.config import HelmsmanConfig, ModelChoice

KEY_PLACEHOLDER = "proxy-injected"


def chat_model(config: HelmsmanConfig, choice: ModelChoice) -> ChatOpenAI:
    provider = config.providers[choice.provider]
    return ChatOpenAI(
        model=choice.model,
        base_url=provider.base_url,
        api_key=os.environ.get(provider.api_key_env) or KEY_PLACEHOLDER,
        max_tokens=choice.max_tokens,
        temperature=0,
        timeout=180,
        max_retries=3,
    )


def candidates(config: HelmsmanConfig, role: str) -> list[ModelChoice]:
    """The role's model followed by its fallbacks, in the order to try them."""
    primary = config.role(role)
    return [ModelChoice(**primary.model_dump(exclude={"fallbacks"})), *primary.fallbacks]


@dataclass
class Usage:
    """Tokens and estimated cost per role and model, for budgets and the PR body."""

    by_model: dict[str, list[int]] = field(default_factory=dict)  # "role:model" -> [in, out]
    usd: float = 0.0
    calls: int = 0

    @property
    def tokens(self) -> int:
        return sum(i + o for i, o in self.by_model.values())

    def add(self, role: str, choice: ModelChoice, message: AIMessage) -> None:
        meta: Any = message.usage_metadata or {}
        tokens_in, tokens_out = int(meta.get("input_tokens", 0)), int(meta.get("output_tokens", 0))
        totals = self.by_model.setdefault(f"{role}:{choice.provider}/{choice.model}", [0, 0])
        totals[0] += tokens_in
        totals[1] += tokens_out
        price_in, price_out = choice.usd_per_mtok
        self.usd += (tokens_in * price_in + tokens_out * price_out) / 1_000_000
        self.calls += 1

    def to_dict(self) -> dict[str, Any]:
        return {"by_model": self.by_model, "usd": round(self.usd, 4), "calls": self.calls}


class ModelUnavailable(RuntimeError):
    pass


def invoke_with_fallbacks(
    config: HelmsmanConfig,
    role: str,
    usage: Usage,
    call: Any,
    build: Any = None,
) -> tuple[Any, ModelChoice]:
    """Try each candidate model in turn. `build(model)` adapts the model (tools,
    structured output); `call(runnable)` invokes it. Returns the result and the
    model that produced it."""
    errors = []
    for choice in candidates(config, role):
        model: BaseChatModel = chat_model(config, choice)
        runnable = build(model) if build else model
        try:
            return call(runnable), choice
        except Exception as exc:  # noqa: BLE001 - any provider error means "try the next model"
            errors.append(
                f"{choice.provider}/{choice.model}: {type(exc).__name__}: {str(exc)[:200]}"
            )
    raise ModelUnavailable("; ".join(errors))
