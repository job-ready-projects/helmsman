# ADR 0003: LangGraph as the agent framework, Claude as one model among several

- Status: Accepted (decided by Thang, 2026-12-17)
- Date: 2026-12-17
- Supersedes: the "Claude Agent SDK" choice in `docs/PLAN.md` (step 8 and the
  orchestration-frameworks qualification)

## Context

The plan built the looping agents (Developer, Regression Test, Security
triage) on the Claude Agent SDK, with LangGraph and Microsoft Agent Framework /
AutoGen as a measured comparison at H5.

The job posting asks to "evaluate and implement orchestration frameworks such
as LangChain, AutoGen, CrewAI, and Claude Agent SDK", with "or equivalent". The
company's stack lists Claude and LangChain/AutoGen. Two further constraints:

- Development runs cost money on every iteration. Being able to use free or
  cheap tiers from several providers keeps H1 to H3 affordable.
- The Claude Agent SDK only runs Claude models, so it would tie every agent
  to one provider.

## Decision

1. **LangGraph (LangChain) is the framework for the looping agents.** The
   Developer, Regression Test and Security-triage agents are LangGraph graphs
   with typed state, tool nodes and checkpointing.
2. **Microsoft Agent Framework / AutoGen is the bake-off comparison** at H5:
   the same agent re-implemented and run on the same Fairway-Bench subset, with
   results in an ADR.
3. **CrewAI is optional**, added last as a third bake-off entry only if time
   allows.
4. **Models sit behind a provider interface** (LangChain chat models):
   Anthropic Claude, OpenAI, Google and NVIDIA-hosted models are selectable per
   step by configuration. Free tiers are allowed for development runs; reported
   results always state the model and provider used.
5. **Claude stays demonstrable as a model choice.** At least one published
   Fairway-Bench run uses Claude, since it is in the company's stack.
6. **The twelve-step pipeline stays our own state machine.** LangGraph runs
   inside steps 8 to 10; the outer pipeline, gates and checkpoints remain plain
   Python, as before. This keeps "code disposes" independent of any framework.

## What changes in the plan

| Before | After |
|---|---|
| Step 8: Claude Agent SDK loop with path/command allowlist **hooks** | Step 8: LangGraph agent; the path/command allowlist is a policy check in a wrapper around every tool, before it runs |
| Model routing: small Claude model for grooming, strong for coding | Routing by role across providers: small/cheap model for grooming and classification, strong model for coding and review, set in config |
| Prompt caching | Prompt caching where the provider supports it (Anthropic, OpenAI); measured in the cached-vs-uncached ablation for those providers only |
| Bake-off at H5: SDK vs LangGraph vs Agent Framework | Bake-off at H5: LangGraph vs Agent Framework (CrewAI optional) |
| CrewAI cut | CrewAI optional, last |

## Alternatives considered

- **Keep the Claude Agent SDK as the main framework.** Least glue for a
  Claude-only agent, and the plan already described it. Rejected: one
  provider for every run, so no free tiers and no cross-model results.
- **Agent Framework / AutoGen as the main framework.** It is in the company's
  stack too. Rejected as the main choice: LangGraph's explicit graph, typed
  state and checkpointing map more directly onto the "code disposes" design, and
  the LangChain ecosystem covers more providers. It stays as the comparison.
- **No framework: a hand-written tool loop.** The smallest dependency, but the
  qualification is about using orchestration frameworks, so it would prove less.

## Consequences

- The "orchestration frameworks" evidence becomes: a LangGraph implementation
  in production use, plus a measured comparison with Agent Framework.
- Results depend on the model as much as the framework. Every eval report
  records provider, model and version, and framework comparisons hold the model
  fixed.
- Free tiers have rate limits and may change. They are for development only.
  Nightly and published runs use paid tiers with a fixed budget.
- Tool permissions no longer rely on SDK hooks. The policy wrapper is our own
  code and needs its own adversarial tests (already planned for H2).
- Shipyard's tool-call policy hook (S2) becomes a framework-neutral wrapper,
  which suits a reusable SDK better anyway.
