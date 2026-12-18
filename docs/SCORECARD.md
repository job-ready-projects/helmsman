# Qualification-to-evidence scorecard

Re-scored when a milestone lands. Strength scale:

- **None**: nothing a reviewer can open yet.
- **Planned**: designed, not built.
- **Partial**: built, not measured, or measured on a toy.
- **Strong**: built, measured, and the evidence link works.

Last scored: 2026-12-17 (H0 complete, pending merge). Nothing is Strong until
there is a link in the evidence column.

## Essential (Project 1: Helmsman)

| Job qualification | Application evidence | Strength |
|---|---|---|
| Production agentic pipelines | Twelve-step state machine running on Azure; a real issue -> draft PR run with trace | Planned (H1, H4) |
| Strong typed Python | Pydantic models at every model boundary, mypy strict in CI, Hypothesis tests for the state machine. So far: `helmsman.bench` (typed models, mypy strict, 22 tests) and Fairway risk-api (mypy strict, 131 tests) | Partial (H0 tooling only; agent code from H1) |
| Orchestration frameworks | LangGraph implementation of the looping agents + bake-off ADR against Microsoft Agent Framework/AutoGen on the same tasks, model held fixed (CrewAI optional); [ADR 0003](adr/0003-langgraph-main-framework.md) | Planned (H1, H5) |
| Prompt engineering as versioned, tested artefacts | `prompts/<agent>/<version>.md`, pinned manifest, smoke eval gate on prompt PRs | Planned (H1, H3) |
| Tool calling | Developer Agent tools behind a path/command policy wrapper; `tool_calls` audit table; adversarial tool-call tests | Planned (H1, H2) |
| RAG measured by recall@k | Tree-sitter chunking, hybrid search, 50-query set with recall@5/10 and MRR; RAG-vs-grep ablation | Planned (H3) |
| Structured outputs | Grooming, plan, security and AC verdicts as validated schemas; contract tests on recorded responses | Planned (H1, H2) |
| Agent eval, monitoring, reliability | Fairway-Bench report (resolved rate, pass^3, cost, p95), SigNoz dashboards, failure taxonomy. So far: the benchmark itself, 40 tasks each validated mechanically ([validation report](../evals/fairway_bench/reports/validation.md)) | Partial (benchmark ready; no agent results yet) |
| Deterministic-vs-AI judgment | Decision record per step: why code, why model, what checks the model | Planned (H1, H2) |
| AI in code review / tests / CI / PRs | Regression Test Agent, security review agent, AC validation, eval gate in CI, templated draft PRs | Planned (H2, H3) |
| Azure with cost / latency / reliability | Bicep, OIDC deploys, Service Bus with DLQ, Container Apps Jobs, cost report, runbook | Planned (H4) |
| Vector DB + embedding pipeline | Azure AI Search index (pgvector locally), incremental re-index on push | Planned (H3) |
| Claude and multi-provider LLMs | Provider interface with Claude, OpenAI, Google, NVIDIA; per-step model routing; at least one published bench run on Claude; results by model | Planned (H1, H3, H5) |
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
