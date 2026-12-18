# Qualification-to-evidence scorecard

Re-scored when a milestone lands. Strength scale:

- **None**: nothing a reviewer can open yet.
- **Planned**: designed, not built.
- **Partial**: built, not measured, or measured on a toy.
- **Strong**: built, measured, and the evidence link works.

Last scored: 2026-12-18 (H1 walking skeleton, pending merge). Nothing is Strong until
there is a link in the evidence column.

## Essential (Project 1: Helmsman)

| Job qualification | Application evidence | Strength |
|---|---|---|
| Production agentic pipelines | Twelve-step state machine running on Azure; a real issue -> draft PR run with trace. So far: [first unattended run](../evals/runs/h1-first-run/README.md), FB-01 issue to pushed branch and PR body in 141 s, crash/resume property-tested | Partial (H1 local; Azure in H4) |
| Strong typed Python | Pydantic models at every model boundary, mypy strict in CI, Hypothesis tests for the state machine. So far: 27 modules mypy-strict, 94 tests including Hypothesis properties for crash/resume and path policy; Fairway risk-api (mypy strict, 131 tests) | Partial (measured in CI once merged) |
| Orchestration frameworks | LangGraph implementation of the looping agents + bake-off ADR against Microsoft Agent Framework/AutoGen on the same tasks, model held fixed (CrewAI optional); [ADR 0003](adr/0003-langgraph-main-framework.md). So far: Developer Agent as a LangGraph graph with budgets (`agent/developer.py`) | Partial (H1 built; bake-off H5) |
| Prompt engineering as versioned, tested artefacts | `prompts/<agent>/<version>.md`, pinned manifest, smoke eval gate on prompt PRs. So far: two prompts pinned by sha256, a test fails when a pinned prompt is edited | Partial (eval gate H3) |
| Tool calling | Developer Agent tools behind a path/command policy wrapper; `tool_calls` audit table; adversarial tool-call tests. So far: all three built; the first run made 33 tool calls, 4 refused by policy ([log](../evals/runs/h1-first-run/tool-calls.jsonl)) | Partial (prompt-injection tests H2) |
| RAG measured by recall@k | Tree-sitter chunking, hybrid search, 50-query set with recall@5/10 and MRR; RAG-vs-grep ablation | Planned (H3) |
| Structured outputs | Grooming, plan, security and AC verdicts as validated schemas; contract tests on recorded responses. So far: grooming schema + code checks + retry | Partial (H1 grooming; rest H2) |
| Agent eval, monitoring, reliability | Fairway-Bench report (resolved rate, pass^3, cost, p95), SigNoz dashboards, failure taxonomy. So far: 40 validated tasks ([validation report](../evals/fairway_bench/reports/validation.md)); `helmsman-bench score` with resolved and CI-clean; first agent score: FB-01 resolved, not CI-clean | Partial (1 task scored; full bench H3) |
| Deterministic-vs-AI judgment | Decision record per step: why code, why model, what checks the model. So far: recorded for every step of every run and printed in the PR body ([example](../evals/runs/h1-first-run/decision-record.txt)) | Partial (gates in H2) |
| AI in code review / tests / CI / PRs | Regression Test Agent, security review agent, AC validation, eval gate in CI, templated draft PRs | Planned (H2, H3) |
| Azure with cost / latency / reliability | Bicep, OIDC deploys, Service Bus with DLQ, Container Apps Jobs, cost report, runbook | Planned (H4) |
| Vector DB + embedding pipeline | Azure AI Search index (pgvector locally), incremental re-index on push | Planned (H3) |
| Claude and multi-provider LLMs | Provider interface with Claude, OpenAI, Google, NVIDIA; per-step model routing; at least one published bench run on Claude; results by model. So far: Google + NVIDIA routed per role with fallbacks; Gemini multi-turn limitation found and recorded ([ADR 0004](adr/0004-h1-walking-skeleton-choices.md)) | Partial (Claude run needs a budget) |
| Some C# / .NET | `ais-ingest` .NET 8 worker in Fairway (nullable, warnings as errors, 39 xUnit tests); 8 bench tasks in C#; results split by language at H5 | Partial (built; agent results by language at H5) |

## Advantages (Project 2: Shipyard)

| Job qualification | Application evidence | Strength |
|---|---|---|
| Internal developer platform | Backstage catalogue + scaffolder template | Planned (S4) |
| Platform / infra automation | Template creates repo, eval skeleton, CI and Bicep module | Planned (S4) |
| Governance and eval standards | `agent.yaml`, autonomy tiers T0 to T4 enforced by policy hook, reusable eval gate | Planned (S2) |
| Reusable framework | Python SDK; Helmsman rebuilt on it; two further agents built from it | Planned (S1, S3, S5) |
| TypeScript | Backstage plugin page, observability MCP server | Planned (S3, S4) |
| Adoption / enablement | Playbook, tutorial, workshop recording, rollout RFC, friction log | Planned (S5) |

## Supporting asset (Fairway)

| Item | Evidence | Strength |
|---|---|---|
| Realistic target codebase | `fairway` repo: FastAPI risk-api (26 API operations, committed OpenAPI spec), .NET 8 worker, CI on SQLite + Postgres 16 + .NET, 2 ADRs, 52 commits | Strong once the Fairway PRs merge |
| Fairway-Bench, 40 validated tasks | `evals/fairway_bench/`, [validation report](../evals/fairway_bench/reports/validation.md), [ADR 0002](adr/0002-fairway-bench-design.md) | Strong once merged |
