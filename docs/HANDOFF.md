# Handoff: how to continue the work

Written 2026-12-17; updated at the end of H0. For whoever picks this up
next, human or agent. Read `docs/PLAN.md` first; this file says where things
stand and what to do next. The full plan is also in the claude.ai doc "Build
plans: agentic portfolio projects"
(https://claude.ai/artifact/U3pnWn2qDRHrfM6wCdxWGC).

## 1. Where things stand (end of H0)

H0 is done locally and pushed; it is complete once the PRs below are merged.
**40 of 40 Fairway-Bench tasks are valid**
([report](../evals/fairway_bench/reports/validation.md)).

### Branches waiting for review

GitHub API access from the session was blocked, so the PRs have to be opened
by hand (GitHub prints a "Create a pull request" link after each push). Each
branch builds on the one before it, so open each PR against the previous
branch, or merge them in this order:

| Repo | Branch | Base | What |
|---|---|---|---|
| fairway | `feat/risk-api-first-slice` | `main` | risk-api: rules, models, first 14 endpoints, ADR 0001 |
| fairway | `ci/checks-and-openapi` | previous | CI (SQLite, Postgres 16), compose file, committed OpenAPI spec |
| fairway | `feat/ais-ingest` | previous | .NET 8 worker, ADR 0002, .NET CI job |
| fairway | `bench/tasks-01-13` | previous | contributing guide; tasks FB-01 to FB-13 |
| fairway | `bench/tasks-14-27` | previous | tasks FB-14 to FB-27 |
| fairway | `bench/tasks-28-40` | previous | tasks FB-28 to FB-40, plus ais-ingest sending the API key |
| helmsman | `docs/plan-and-scorecard` | `main` | plan, repo-layout ADR, scorecard, traceability, this file |
| helmsman | `feat/fairway-bench` | previous | `helmsman-bench` tool, 40 tasks, validation report, ADR 0002 |
| helmsman | `docs/adr-0003-framework-switch` | previous | ADR 0003: LangGraph replaces the Claude Agent SDK |

**Merge Fairway PRs with a merge commit, never squash.** Task commits are
found by trailer, so rebase-merging is safe but changes hashes: re-run
`helmsman-bench extract` and `validate` afterwards and commit the result.

### What exists

- **fairway/risk-api**: Python 3.12, FastAPI, SQLAlchemy 2, Pydantic 2, uv.
  26 API operations; scoring rules are pure functions of a snapshot, an `as_of`
  date and a `ScoringPolicy`; writes need `X-API-Key` (`FAIRWAY_API_KEY`).
  131 tests on SQLite and on Postgres 16; ruff, mypy strict.
- **fairway/ais-ingest**: .NET 8 worker: untrusted JSON position reports to
  port calls via geofences, posted to risk-api. 39 xUnit tests, nullable on,
  warnings as errors.
- **helmsman/helmsman-bench**: `extract` and `validate` commands, typed
  Pydantic models, 23 tests on a synthetic repo.
- **helmsman/evals/fairway_bench**: 40 tasks (15 bug, 15 feature, 5 refactor,
  5 security; 8 C#), each with a hand-written `issue.md`.

Check it still works:

```bash
cd fairway/services/risk-api && uv sync && uv run pytest -q && uv run mypy src tests scripts
cd ../ais-ingest && dotnet test
cd ../../../helmsman && uv sync && uv run pytest -q
uv run helmsman-bench validate --repo ../fairway   # about 5 minutes, needs .NET 8
```

### Decisions made without Thang (recorded, easy to revisit)

- Bug tasks come from feature commits that shipped a subtle defect, fixed by a
  later commit ([ADR 0002](adr/0002-fairway-bench-design.md)). The bench README
  says the bugs are seeded.
- ais-ingest writes through risk-api's HTTP API, not the database (fairway
  ADR 0002).
- risk-api fails closed: with no `FAIRWAY_API_KEY` set, writes return 503.
- Validation compares exit codes. The report shows the line explaining each
  base failure; all 40 were checked by hand: assertion failures, or missing
  modules/types for refactors and new APIs, as intended.

### Known gaps

- CI workflows in both repos have not run on GitHub yet; they run when the
  PRs are opened. Locally, every step they run passes.
- Deleting a vessel that is on the watchlist fails on Postgres (foreign key;
  SQLite doesn't enforce it, so tests pass). Left in as a candidate for a
  future task; the validator only runs SQLite.
- `ais-ingest` reads from a JSON-lines file; the Service Bus source belongs
  with the Azure work in H4.

## 2. Next work: H1 (needs Thang's go-ahead: it spends API money)

H1 is the walking skeleton: state machine (steps 1, 3, 8, 12 real; others
pass-through), Grooming call, Developer Agent (LangGraph, see ADR 0003) in an isolated
container, deterministic push and draft PR. Done when one Fairway-Bench task
goes issue -> draft PR unattended. Suggested first task: FB-01 (smallest).

Models: start development runs on a free tier through the provider
interface; confirm which providers' keys Thang will provide.

Before starting, confirm with Thang: the API budget for H1, which test repo or
fork the agent may open PRs against (not `fairway` itself, whose history is
the benchmark), and GitHub App or token setup for the orchestrator.

## 3. Rules to keep

- Every feature, design choice and test traces to a job qualification and
  produces evidence a reviewer can open. Add a row to `TRACEABILITY.md` for it;
  if it proves nothing, challenge or cut it.
- The LLM proposes, code disposes. Every claim gets an eval and a number.
  Agents open draft PRs and never merge.
- One ADR per significant decision, with alternatives and trade-offs.
- Small commits, conventional messages (`feat(api): ...`, `docs: ...`).
- Rules code stays pure: no clock, no database, no I/O. Pass `as_of` in.
- Application code must work on SQLite and Postgres (fairway ADR 0001).

## 4. GitHub access: known problem

- In session 1, the Claude Code cloud session could push with Thang's
  fine-grained tokens, but could not open PRs: the session's proxy blocks the
  GitHub API for repos not attached to the session, and attaching needs
  Thang's GitHub account connected to Claude
  (https://claude.ai/connect-github, plus the Claude GitHub App installed on
  `job-ready-projects`).
- Fix that first, or open PRs from the links GitHub prints after a push.
- The two tokens were pasted into chat. Thang should revoke them; do not put
  tokens in files, git config or remote URLs.
- In the cloud session, GraphQL is blocked: `gh pr create` fails; use
  `gh api repos/<owner>/<repo>/pulls -f ...` instead.
