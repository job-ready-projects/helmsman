# Qualification-to-evidence scorecard

Re-scored when a milestone lands. Strength scale:

- **None**: nothing a reviewer can open yet.
- **Planned**: designed, not built.
- **Partial**: built, not measured, or measured on a toy.
- **Strong**: built, measured, and the evidence link works.

Last scored: 2026-12-17 (H0 in progress). Nothing is Strong until there is a
link in the evidence column.

## Essential (Project 1: Helmsman)

| Job qualification | Application evidence | Strength |
|---|---|---|
| Production agentic pipelines | Twelve-step state machine running on Azure; a real issue -> draft PR run with trace | Planned (H1, H4) |
| Strong typed Python | Pydantic models at every model boundary, mypy strict in CI, Hypothesis tests for the state machine | Planned (H1) |
| Orchestration frameworks | Claude Agent SDK implementation + bake-off ADR against LangGraph and Microsoft Agent Framework on the same tasks | Planned (H1, H5) |
| Prompt engineering as versioned, tested artefacts | `prompts/<agent>/<version>.md`, pinned manifest, smoke eval gate on prompt PRs | Planned (H1, H3) |
| Tool calling | Developer Agent tools with allowlist hooks; `tool_calls` audit table; adversarial tool-call tests | Planned (H1, H2) |
| RAG measured by recall@k | Tree-sitter chunking, hybrid search, 50-query set with recall@5/10 and MRR; RAG-vs-grep ablation | Planned (H3) |
| Structured outputs | Grooming, plan, security and AC verdicts as validated schemas; contract tests on recorded responses | Planned (H1, H2) |
| Agent eval, monitoring, reliability | Fairway-Bench report (resolved rate, pass^3, cost, p95), SigNoz dashboards, failure taxonomy | Planned (H3, H4) |
| Deterministic-vs-AI judgment | Decision record per step: why code, why model, what checks the model | Planned (H1, H2) |
| AI in code review / tests / CI / PRs | Regression Test Agent, security review agent, AC validation, eval gate in CI, templated draft PRs | Planned (H2, H3) |
| Azure with cost / latency / reliability | Bicep, OIDC deploys, Service Bus with DLQ, Container Apps Jobs, cost report, runbook | Planned (H4) |
| Vector DB + embedding pipeline | Azure AI Search index (pgvector locally), incremental re-index on push | Planned (H3) |
| Some C# / .NET | `ais-ingest` worker in Fairway; 8 bench tasks touch .NET; results split by language | Planned (H0, H5) |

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
| Realistic target codebase | `fairway` repo: FastAPI risk-api, .NET worker, tests, OpenAPI, ADRs | Partial (first slice of risk-api, local only) |
| Fairway-Bench, 40 validated tasks | Validation report: gold passes, base fails, for all 40 | None |
