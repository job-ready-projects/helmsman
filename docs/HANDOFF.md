# Handoff: how to continue the work

Written 2026-12-17; updated 2026-12-18 for H1. For whoever picks this up
next, human or agent. Read `docs/PLAN.md` first; this file says where things
stand and what to do next. The full plan is also in the claude.ai doc "Build
plans: agentic portfolio projects"
(https://claude.ai/artifact/U3pnWn2qDRHrfM6wCdxWGC).

## 1. Where things stand (H1 walking skeleton built, pending merge)

H0 is merged (Fairway and Fairway-Bench, 40 of 40 tasks valid). H1 is on
helmsman branch `feat/h1-walking-skeleton`, waiting for review: one issue goes
to a pushed branch and a draft PR body with no human input.

**First unattended run** ([evidence](../evals/runs/h1-first-run/README.md)):
FB-01, 141 s, 34 model calls, about 371k tokens, $0 on free tiers.
- Fairway-Bench: **resolved** (hidden tests and full suite pass), **not
  CI-clean** (ruff found a leftover scratch file and unformatted tests).
- Step 9 now runs the target's full CI checks, and a retry continues from
  the previous attempt. Neither has been tried on a live model yet.

### How to run it

```bash
uv sync
uv run pytest -q                                   # 94 tests, about 25 s
export HELMSMAN_GITHUB_TOKEN=...                   # fine-grained, fairway-sandbox only
uv run helmsman run --issue-file evals/fairway_bench/tasks/FB-01/issue.md --ref "Fairway-Bench FB-01"
uv run helmsman show <run id>                      # decision record, tool calls, usage
uv run helmsman resume <run id>                    # after a crash
uv run helmsman-bench score --repo ../fairway --task FB-01 --patch .helmsman/runs/<run id>/agent.patch
```

Before a run, reset the sandbox's `main` to the task's base commit. For FB-01
that is `68bdd93`; take the base for any other task from its `task.yaml`. In
the cloud session, the Google and NVIDIA keys are injected by the network
proxy, so no environment variable is needed. Elsewhere, set
`GOOGLE_API_KEY` and `NVIDIA_API_KEY`.

### What exists in H1

| Module | Purpose |
|---|---|
| `pipeline/machine.py` | ordered steps, outcome recorded before moving on, resume by replay, `goto` for the test -> implement loop |
| `pipeline/steps.py` | the twelve handlers; 4-7, 10 and 11 are recorded pass-throughs |
| `pipeline/pr_body.py` | templated draft PR body |
| `agent/groomer.py` | structured-output grooming, checked by code, one retry |
| `agent/developer.py` | LangGraph tool loop with step, token, dollar and time budgets |
| `agent/policy.py`, `agent/tools.py` | path and command policy; the tools; no-secret, no-network command environment |
| `store.py` | runs, steps, append-only tool_calls (SQLite triggers) |
| `llm.py`, `config.py`, `helmsman.yaml` | per-role models with fallbacks over OpenAI-compatible endpoints, budgets, policy, target |
| `prompts.py`, `prompts/` | prompts pinned by sha256 |
| `workspace.py`, `github.py` | clone/reset/diff/push with the token passed via env only; draft PR via API, falling back to a local `pr.md` |
| `runner.py`, `cli.py` | `helmsman run / resume / show` |
| `bench/score.py` | `helmsman-bench score`: resolved and CI-clean |

Decisions are in [ADR 0004](adr/0004-h1-walking-skeleton-choices.md):
- Gemini cannot run multi-turn tool calls over its OpenAI-compatible endpoint, so NVIDIA models run the Developer Agent.
- Agent commands get no secrets and no network.
- The PR falls back to a local draft when the GitHub API is blocked.
- Step 9 runs the target's CI checks.
- A retry continues from the previous attempt.

### Known gaps

- The draft PR for the first run has to be opened by hand. The branch
  `helmsman/20261218-042921-d1cee2` is on fairway-sandbox and its body is in
  `evals/runs/h1-first-run/pr.md` (see section 4).
- No container isolation yet (H4). The command allowlist, the scrubbed
  environment and the write policy stand in for it.
- The test step runs every check for each touched service. ais-ingest has
  only `dotnet test`; its build already fails on warnings.
- From H0: deleting a watched vessel fails on Postgres (foreign key); CI in
  both repos has not run on GitHub yet; ais-ingest reads a file, not Service
  Bus.

## 2. Next work

1. **Thang decides the budget.** The figures to decide from are in the H1 PR description.
2. Run FB-01 again to see the CI-check loop catch the lint failure. Then run
   2 or 3 more tasks (one C#) on the free tiers to see how it behaves across
   task types.
3. H2: real gates for clarify, risk, plan and approval, the security step,
   AC validation, and prompt-injection tests on issue text.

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
