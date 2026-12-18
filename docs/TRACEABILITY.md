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

## H1: walking skeleton (one issue -> one draft PR, unattended)

| Built item | Proves | Evidence | Status |
|---|---|---|---|
| Twelve-step state machine; each outcome recorded before moving on; resume by replay | PIPE, PY | `src/helmsman/pipeline/machine.py`; Hypothesis test: crash at any step, resume, same history as an uninterrupted run | done |
| Decision record per step (code / model / pass-through, with rationale) in the store and the PR body | JUDG | `helmsman show <run>`; [first run's record](../evals/runs/h1-first-run/decision-record.txt) | done |
| Grooming: structured output (`GroomingResult`), checked by code, one retry with the reasons | STRUCT, JUDG | `src/helmsman/agent/groomer.py`, `grooming_problems()`, tests | done |
| Developer Agent as a LangGraph loop with step, token, dollar and time budgets | ORCH, TOOL | `src/helmsman/agent/developer.py`; tests with a scripted model | done |
| Tool policy wrapper and append-only `tool_calls` audit table | TOOL, GOV | `agent/policy.py`, `agent/tools.py`, SQLite triggers; adversarial tests (traversal, symlinks, `.git`, metacharacters, Hypothesis path property) | done |
| Prompts as versioned files pinned by sha256 | PROMPT | `prompts/`, `prompts/manifest.yaml`; a test that editing a pinned prompt fails | done (eval gate in H3) |
| Per-role model routing with fallbacks over OpenAI-compatible endpoints (Google, NVIDIA; Claude by config) | Multi-provider LLMs | `helmsman.yaml`, `src/helmsman/llm.py`, [ADR 0004](adr/0004-h1-walking-skeleton-choices.md) | done |
| Step 9 runs the target's own CI checks; failures loop back to the agent | SDLC, JUDG | `pipeline/steps.py` `test`; pipeline test with a retry | done |
| Deterministic push + templated draft PR body (spec, AC table, checks, decision record, provenance, cost) | SDLC | [pr.md from the first run](../evals/runs/h1-first-run/pr.md) | done (API fallback to a local draft, ADR 0004) |
| `helmsman-bench score`: resolved and CI-clean | EVAL | `src/helmsman/bench/score.py`; [first score](../evals/runs/h1-first-run/score.json) | done |
| First unattended run on FB-01 | PIPE, EVAL | [evals/runs/h1-first-run](../evals/runs/h1-first-run/README.md): resolved yes, CI-clean no, 141 s, $0 | done |

## H2 to H6, S1 to S5

Filled in when each milestone starts, from the step table in `PLAN.md`.

## Challenged or cut

| Item | Why |
|---|---|
| (from plan) custom approval UI, multi-agent debate, auto-merge, fine-tuning, Databricks/Delta Lake, AKS, OPA, own GitHub MCP server, second .NET service | No qualification they prove that isn't proven more cheaply elsewhere |
| Claude Agent SDK as the agent framework (ADR 0003) | Single-provider; LangGraph proves the same qualification, runs any provider's models and is in the company's stack |
| CrewAI | Optional, last: a third bake-off entry only if time allows |
