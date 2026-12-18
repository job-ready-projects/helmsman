# Handoff: how to continue the work

Written 2026-12-17 at the end of the first session. For whoever picks this up
next, human or agent. Read `docs/PLAN.md` first; this file says where things
stand and what to do next. The full plan is also in the claude.ai doc "Build
plans: agentic portfolio projects"
(https://claude.ai/artifact/U3pnWn2qDRHrfM6wCdxWGC).

## 1. Where things stand

| Repo | Branch | State |
|---|---|---|
| `job-ready-projects/fairway` | `main` | one empty "initial commit" |
| | `feat/risk-api-first-slice` | 6 commits, pushed. PR not opened yet (see 4) |
| `job-ready-projects/helmsman` | `main` | one empty "initial commit" |
| | `docs/plan-and-scorecard` | plan, ADR 0001, scorecard, traceability matrix, this file. PR not opened yet |
| `shipyard` | — | not created; not needed until S1 |

Decided and agreed with Thang:

- Three repos, not a monorepo (`helmsman/docs/adr/0001-repo-layout.md`).
  Fairway-Bench lives in `helmsman/evals/fairway_bench/`, never in `fairway`.
- All work goes in through pull requests. `main` is never pushed to directly
  after the initial commit. Thang reviews and merges.
- Commits are authored as "Claude"; Thang said that is fine.
- No API money is spent and no new GitHub repos are created without Thang's
  confirmation. H0 needs neither.

### Fairway risk-api (done in the first PR)

`services/risk-api`: Python 3.12+, FastAPI, SQLAlchemy 2, Pydantic 2, uv.

- `rules/`: pure scoring functions of a `VesselSnapshot` and an `as_of` date.
  Factors: flag list (white 0 / grey 12 / unknown 15 / black 25), age bands
  (0 / 5 / 12 / 20), detentions in 36 months (10 each, cap 25), high-risk port
  calls in 12 months (3 each, cap 15), active sanctions (40). Total capped at
  100. Bands low <25, medium <50, high <75, critical >=75 or any active
  sanctions. IMO check-digit validation.
- 14 endpoints: health, vessel CRUD, list/add detentions, port calls,
  sanctions hits, `GET /vessels/{imo}/risk-score?as_of=`,
  `GET /reference/flags/{flag}`.
- Tests: 53, in-memory SQLite per test (fairway ADR 0001). ruff and mypy
  strict are clean.

Check it still works:

```bash
cd fairway/services/risk-api && uv sync && uv run pytest -q \
  && uv run ruff check . && uv run mypy src tests
```

## 2. Next work, in order (rest of H0)

H0 is done when every one of 40 gold patches passes its hidden tests and the
base commit fails them. Do these as separate small PRs.

1. **Fairway CI** (`fairway/.github/workflows/ci.yml`): ruff, mypy, pytest on
   SQLite, and a second job against a Postgres 16 service container, as ADR 0001
   promises. Add `docker-compose.yml` with Postgres for local runs.
2. **OpenAPI spec**: export `openapi.json` into the repo and add a test that
   fails if it is out of date.
3. **ais-ingest** (`services/ais-ingest`): .NET 8 worker service.
   - Reads AIS messages from a queue behind an `IMessageSource` interface (an
     in-memory or file-backed source for tests; Azure Service Bus adapter later).
   - Detects port arrival/departure from position and speed against a small
     port-geofence table, and calls risk-api `POST /vessels/{imo}/port-calls`.
   - xUnit tests. The container used in session 1 had no `dotnet`; install the
     .NET 8 SDK first.
   - Keep it small: the plan cuts any second .NET service.
4. **Write Fairway's history so it can become a benchmark.** Fairway-Bench tasks
   are made by reverting finished commits, so each future feature, fix and
   refactor should land as one self-contained commit with its tests. Aim for
   the mix the bench needs: 15 bug fixes, 15 small features, 5 refactors,
   5 security-sensitive, with 8 touching .NET. Be honest in the bench README that
   the bugs are seeded by us.
5. **Fairway-Bench format** in `helmsman/evals/fairway_bench/`:
   ```
   tasks/<id>/
     task.yaml        # id, category, language, base_commit, gold_commit, title
     issue.md         # the GitHub issue text the agent sees
     gold.patch       # the finished change (source only)
     hidden_tests/    # tests the agent never sees
   ```
   Validate `task.yaml` with a Pydantic model.
6. **Bench validator** (`helmsman/evals/fairway_bench/validate.py`): for each
   task, shallow-checkout `fairway` at `base_commit`, add hidden tests, run them
   and expect failure; apply `gold.patch`, run them again and expect success.
   Write a JSON + Markdown report. That report is the H0 evidence.
7. **Re-score** `docs/SCORECARD.md` and `docs/TRACEABILITY.md` when H0 lands.

After H0 comes H1 (walking skeleton: state machine, Grooming, Developer Agent,
PR step). That spends API money, so confirm with Thang before starting.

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
