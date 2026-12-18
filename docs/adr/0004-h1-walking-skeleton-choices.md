# ADR 0004: H1 walking-skeleton choices (models, isolation, GitHub fallback, retries)

- Status: Proposed (Thang to accept or change at PR review)
- Date: 2026-12-18
- Context milestone: H1, one issue to one draft PR, unattended

## Context

H1 needs a pipeline that runs one Fairway-Bench task from issue to draft PR
with no human in the loop, on free model tiers (Google and NVIDIA) until Thang
sets a budget. Building it turned up five constraints that shape the design.

1. **Gemini over the OpenAI-compatible endpoint fails multi-turn tool calls.**
   `gemini-3.5-flash` and `gemini-3.5-flash-lite` answer the first tool-calling
   turn, then return HTTP 400 on the second. The most likely cause is that the
   endpoint expects its "thought signatures" back, and the OpenAI message
   format has nowhere to carry them. The error body is empty, so this is
   unconfirmed. Single-call structured output works.
2. **NVIDIA's free models are reasoning models.** `nemotron-3.5-lightning` and
   `qwen4-35b-a3b` both ran a multi-turn tool loop correctly, but spend
   thousands of tokens thinking first. They need a large `max_tokens`.
3. **This cloud session cannot call the GitHub API for the sandbox repo**
   (403: the repo is not attached, and attaching needs Thang's GitHub account
   linked to Claude). `git push` with a fine-grained token does work.
4. **No container isolation is available for the agent's commands here.**
5. **The first run's patch fixed the bug but would have failed Fairway's CI**
   (ruff: unused imports in a scratch file the agent left behind, unformatted
   tests). The test step had only run pytest.

## Decision

1. **Per-role model routing.** Grooming (a single structured-output call) uses
   `google/gemini-3.5-flash-lite`, falling back to NVIDIA Nemotron. The
   Developer Agent (a multi-turn tool loop) uses `nvidia/nemotron-3.5-lightning`,
   falling back to Qwen. All are reached through `ChatOpenAI` with a
   `base_url`. Every model is named in `helmsman.yaml`, and the PR body records
   which one ran. Claude and OpenAI drop in by config once a budget exists.
2. **The Developer Agent's commands run without secrets and without network.**
   This is the H1 isolation, standing in for a container. Commands get a
   minimal environment (no tokens, no API keys, no proxy variables), and
   `UV_OFFLINE=1` makes uv use the caches filled during `retrieve`. On top of
   that:
   - commands come from a prefix allowlist and run with no shell;
   - paths are normalised and checked against a write allowlist (`services/`)
     and a deny list (`.git/`, `.github/`, key files);
   - every tool call, allowed or not, goes to an append-only `tool_calls`
     table (enforced by SQLite triggers).

   A container per run arrives with Azure Container Apps Jobs in H4.
3. **The orchestrator pushes; the PR opens through the API or falls back to a
   local draft.** `open_pr` re-checks every changed path against the write
   policy before committing, then pushes `helmsman/<run id>`. It tries the
   GitHub REST API. On 401/403/404 it writes `pr.md` and prints the compare
   URL, and a human opens the draft PR by hand from those. The decision
   record says which path was taken. Tokens reach git only through
   `GIT_CONFIG_*` environment variables, never argv, `.git/config` or a
   remote URL.
4. **Step 9 runs the target's CI checks, not just its tests.** For risk-api
   these are pytest, `ruff check`, `ruff format --check` and `mypy`.
   Fairway-Bench scores a patch on two measures:
   - *resolved*: hidden tests and the full suite pass;
   - *CI-clean*: resolved, and the lint, format and type checks pass too.
5. **A retry continues from the previous attempt.** When step 9 fails, the
   workspace is not reset. The agent gets the failing commands' output and
   fixes forward. The first attempt always starts from a clean base. This
   trades strict idempotency of retries (a crash mid-retry resumes from a
   partly edited tree) for not paying for a full attempt (about 360k input
   tokens on FB-01) to fix a lint error.
6. **Steps 4 to 7, 10 and 11 are recorded pass-throughs in H1** (decided_by
   `pass-through`, with the milestone that fills them in). The record never
   implies a gate ran when it did not.

## Consequences

- The skeleton runs end to end on free tiers today. The first run took 141 s,
  34 model calls and about 371k tokens, at $0.
- Results depend on free-tier models. They will be weaker and slower than
  paid ones, and the H5 results-by-model table has to separate the two.
- Until Thang's GitHub account is linked to Claude, a human opens each draft
  PR from the pushed branch and `pr.md`. Nothing else changes: the PR is still
  a draft, and the agent still never merges.
- Agent commands with no network cannot add dependencies. Any task that needs
  a new package will fail with a clear message rather than install one.
