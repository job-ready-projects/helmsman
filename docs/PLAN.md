# Build plan: agentic portfolio projects

Source of truth: the claude.ai doc "Build plans: agentic portfolio projects"
(https://claude.ai/artifact/U3pnWn2qDRHrfM6wCdxWGC). This file is the working
summary kept next to the code. If the two disagree, fix this file.

Target role: Senior AI Engineer (Agentic Systems) at a maritime risk-intelligence
company. Stack: Python primary, Claude + LangChain/AutoGen, Azure App Service /
Service Bus / Key Vault / AI Search, Datadog/SigNoz, some C#/.NET and TypeScript.

## Goals

**Philosophy.** Showcase capabilities, not features. Features are only the
vehicles that make capabilities observable. Every feature, design choice and test
must trace to a job qualification and produce evidence a reviewer can open (a PR,
trace, eval report, ADR, dashboard). Anything that doesn't is challenged. Depth
over breadth.

**Three design rules.**

1. The LLM proposes, code disposes: every AI output is typed (Pydantic),
   validated and checked by deterministic code.
2. Every claim is measured with an eval and a number.
3. Humans stay in charge: agents open draft PRs, never merge.

**Essential qualifications (all proven in Project 1).** Production agentic
pipelines; strong typed Python; orchestration frameworks (LangGraph plus a
measured comparison with Microsoft Agent Framework/AutoGen; CrewAI optional; see
ADR 0003); prompt
engineering as versioned, tested artefacts; tool calling; RAG measured by
recall@k; structured outputs; agent eval/monitoring/reliability;
deterministic-vs-AI judgment (decision record per step); AI in code
review/tests/CI/PRs; Azure with cost/latency/reliability; vector DB + embedding
pipeline.

**Advantages (proven in Project 2).** IDP, platform/infra automation, governance
and eval standards, reusable framework, TypeScript, adoption/enablement.

## Target codebase: Fairway (built first)

- `risk-api`: Python, FastAPI, SQLAlchemy, Postgres. Scores a vessel from flag
  state, age, detention history, port calls, sanctions hits. About 15 endpoints
  and a rules module.
- `ais-ingest`: .NET 8 worker reading AIS messages from a queue and writing
  port-call records.
- Real tests, OpenAPI spec, ADRs, README, real commit history.
- **Fairway-Bench**: 40 tasks (15 bug fixes, 15 small features, 5 refactors,
  5 security-sensitive; 8 touch .NET), made by reverting finished commits. Each
  task has a gold patch, issue text and hidden tests kept outside anything the
  agent container mounts. The agent gets a shallow checkout at the base commit.

## Project 1: Helmsman (about 70% of effort)

Labelled GitHub issue -> reviewed draft PR. A twelve-step state machine (own
~300-line Python, checkpointed to Azure SQL, idempotent steps):

| # | Step | Decided by |
|---|------|-----------|
| 1 | Intake | code |
| 2 | Retrieve context | search |
| 3 | Groom: Given/When/Then criteria, scope, open questions, risk hint | one structured model call |
| 4 | Clarify gate | code |
| 5 | Risk classify | rules; the model hint can only raise risk |
| 6 | Plan | one model call; files must exist and be allowed |
| 7 | Approval gate | only a CODEOWNER's `/agent approve-plan` counts |
| 8 | Implement | Developer Agent: LangGraph agent, isolated container, path/command allowlist enforced by a policy wrapper around every tool, step budget |
| 9 | Test | Regression Test Agent writes a test per criterion; a code runner decides pass/fail; max 3 loops back to step 8 |
| 10 | Security review | Semgrep, Bandit, gitleaks, pip-audit, dotnet vuln check first; then an agent triages and looks for logic flaws; policy in code decides block/warn |
| 11 | AC validation | per-criterion verdict citing a test; code downgrades to `unclear` if the test doesn't exist or didn't pass |
| 12 | Open draft PR | templated body: spec, criteria table, tests, findings, cost, trace link |

Also:

- `/agent revise` and `/agent stop` commands.
- Tree-sitter code chunking (Python and C#) + hybrid search in Azure AI Search
  (pgvector locally), incremental re-index on push, exposed as an MCP
  `search_code` tool.
- OpenTelemetry GenAI spans to SigNoz; append-only `tool_calls` audit table.
- Models behind a provider interface (Anthropic Claude, OpenAI, Google,
  NVIDIA-hosted), chosen per step in config; free tiers allowed for development
  runs, and every result records provider and model. Claude stays one of the
  choices, and at least one published run uses it.
- Model routing by role (small model for grooming/classification, strong for
  coding/review), prompt caching where the provider supports it, per-run
  dollar/token/step/time caps.
- Prompts in `prompts/<agent>/<version>.md` with a pinned manifest.

**Data model.** `runs`, `steps`, `tool_calls`, `approvals`, `eval_runs`,
`eval_results`.

**Security.** Tokens and keys stay in the orchestrator. The agent shell runs with
an empty env and egress limited to package registries. Push is a deterministic
step. Issue text and repo content are untrusted input.

**Azure (Bicep, GitHub Actions with OIDC).** App Service webhook API -> Service
Bus (with DLQ) -> Container Apps Job per run (KEDA scaler) -> Key Vault via
managed identity, Azure SQL, AI Search.

**Testing.** Unit (incl. Hypothesis for the state machine); contract tests with
recorded model responses; integration against a throwaway GitHub repo; security
tests (adversarial tool calls, prompt-injection fixture issue); Bicep what-if.

**Evals.**

- Fairway-Bench end to end: resolved rate, regressions, pass^3, cost/task, p95 time.
- Retrieval: 50 queries, recall@5/10, MRR.
- Grooming: 20 issues, calibrated judge.
- Security: 30 vulnerable + 30 clean diffs, precision/recall.
- AC validation: 40 pairs, false-accept rate.
- Smoke subset of 10 on prompt PRs as a CI gate; full suite nightly with batch pricing.
- Ablations: RAG vs grep, SAST-only vs SAST+agent, rules vs rules+hint, cached
  vs uncached, routed vs single model.
- Failure taxonomy for every failed run.

**Milestones.**

| ID | Scope | Done when |
|----|-------|-----------|
| H0 | Fairway + Fairway-Bench | every gold patch passes its hidden tests and the base commit fails them |
| H1 | Walking skeleton: state machine, Grooming, Developer Agent, PR step | one task goes issue -> PR unattended |
| H2 | Quality agents and gates | |
| H3 | Evals + retrieval | baseline published |
| H4 | Azure production, observability, cost report, runbook, README and video | application-ready |
| H5 | Framework bake-off ADR (LangGraph vs Agent Framework; CrewAI optional), revision loop, results by language and by model | |
| H6 | Case study, competency demonstration guide, final scorecard | |

## Project 2: Shipyard (about 30%)

Extract Helmsman's budget/policy/tracing/eval code into a Python SDK and rebuild
Helmsman on it.

- `agent.yaml` manifest: owner, purpose, autonomy tier, tools/permissions, model
  policy, budgets, eval suite, gates.
- Autonomy tiers T0 Observe to T4 Act within bounds, enforced by a tool-call
  policy hook.
- Eval standard (30+ cases incl. prompt injection, 3 repeats, thresholds) with a
  reusable CI gate.
- Backstage catalogue (`spec.type: ai-agent`) + TypeScript plugin page + FastAPI
  registry API; scaffolder template creating repo, eval skeleton, CI and a Bicep
  module.
- Read-only TypeScript observability MCP server over SigNoz.
- Incident Summary Agent (T1) scored on 15 injected faults with code-checked
  evidence citations.
- Dependency Update Agent (T2) built from the template, with a friction log.
- Enablement kit: patterns playbook, tutorial, workshop recording, rollout RFC.

**Milestones.** S1 extract SDK, S2 governance, S3 incident agent, S4 portal,
S5 adoption proof.

## Changed since the first plan

- **Framework (ADR 0003):** LangGraph replaces the Claude Agent SDK as the
  agent framework; Microsoft Agent Framework/AutoGen is the bake-off
  comparison; CrewAI is optional, last. Claude stays a selectable model.

## Deliberately cut

Custom approval UI, multi-agent debate, auto-merge, fine-tuning,
Databricks/Delta Lake, AKS, OPA, own GitHub MCP server, a second .NET service.

## How we work

- Living traceability matrix (`docs/TRACEABILITY.md`) and qualification-to-evidence
  scorecard (`docs/SCORECARD.md`), re-scored as milestones land.
- An ADR for each significant decision, with alternatives and trade-offs
  (`docs/adr/`).
- Small reviewable commits.
- No GitHub repos created and no API money spent without Thang's confirmation.
