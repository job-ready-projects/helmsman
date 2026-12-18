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
| risk-api rules module (pure, typed, dated inputs) | PY; gives bench tasks with exact expected values | `fairway/services/risk-api/src/risk_api/rules/`, unit tests | first slice done |
| risk-api endpoints (~15) + OpenAPI | PY; realistic target for PIPE | OpenAPI spec, API tests | 8 of ~15 |
| ais-ingest .NET 8 worker | NET | worker + xUnit tests | todo |
| Fairway ADRs | JUDG (engineering judgment in general) | `fairway/docs/adr/` | 1 written |
| Fairway-Bench 40 tasks | EVAL | `helmsman/evals/fairway_bench/`, validation report | todo |
| Bench validator (gold passes, base fails) | EVAL; rule 2 "every claim is measured" | script + CI job output | todo |

## H1 to H6, S1 to S5

Filled in when each milestone starts, from the step table in `PLAN.md`.

## Challenged or cut

| Item | Why |
|---|---|
| (from plan) custom approval UI, multi-agent debate, auto-merge, fine-tuning, CrewAI, Databricks/Delta Lake, AKS, OPA, own GitHub MCP server, second .NET service | No qualification they prove that isn't proven more cheaply elsewhere |
