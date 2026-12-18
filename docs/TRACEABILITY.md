# Traceability matrix

Each row is something we build. It must name the qualification it proves and
the artefact a reviewer opens. A row with no qualification gets cut. A row with
no evidence yet is marked "todo".

Qualification keys: PIPE production agentic pipelines, PY typed Python, ORCH
orchestration frameworks, PROMPT prompt engineering, TOOL tool calling, RAG
retrieval, STRUCT structured outputs, EVAL eval/monitoring/reliability, JUDG
deterministic-vs-AI judgment, SDLC AI in review/tests/CI/PRs, AZ Azure, VEC
vector DB + embeddings, NET C#/.NET, IDP platform, GOV governance, FW reusable
framework, TS TypeScript, ADOPT enablement.

## H0: Fairway and Fairway-Bench

| Built item | Proves | Evidence | Status |
|---|---|---|---|
| risk-api rules module (pure, typed, dated inputs, `ScoringPolicy`) | PY; gives bench tasks with exact expected values | `fairway/services/risk-api/src/risk_api/rules/`, unit tests | done |
| risk-api endpoints + committed OpenAPI spec | PY; realistic target for PIPE | `openapi.json`, a test that fails when it is stale | done (26 operations) |
| Fairway CI: SQLite, Postgres 16, .NET | PY, NET; the bench's tests are trustworthy | `fairway/.github/workflows/ci.yml` | done, not yet run on GitHub |
| ais-ingest .NET 8 worker | NET | worker + 39 xUnit tests | done |
| Fairway ADRs | JUDG (engineering judgment in general) | `fairway/docs/adr/` | 2 written |
| Fairway-Bench 40 tasks (15/15/5/5, 8 C#) | EVAL | `evals/fairway_bench/tasks/`, issue texts | done |
| Bench extractor and validator (`helmsman-bench`) | EVAL, PY; rule 2 "every claim is measured" | `src/helmsman/bench/`, 22 tests, validation report | done |
| Bench design ADR | JUDG | `docs/adr/0002-fairway-bench-design.md` | done |

## H1 to H6, S1 to S5

Filled in when each milestone starts, from the step table in `PLAN.md`.

## Challenged or cut

| Item | Why |
|---|---|
| (from plan) custom approval UI, multi-agent debate, auto-merge, fine-tuning, Databricks/Delta Lake, AKS, OPA, own GitHub MCP server, second .NET service | No qualification they prove that isn't proven more cheaply elsewhere |
| Claude Agent SDK as the agent framework (ADR 0003) | Single-provider; LangGraph proves the same qualification, runs any provider's models and is in the company's stack |
| CrewAI | Optional, last: a third bake-off entry only if time allows |
