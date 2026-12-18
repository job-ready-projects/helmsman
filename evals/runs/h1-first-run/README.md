# H1: first unattended run (FB-01)

Run `20261218-042921-d1cee2`, 2026-12-18. Issue:
[FB-01](../../fairway_bench/tasks/FB-01/issue.md), "PATCH /vessels/{imo} returns 500
when a field is null". Target: `job-ready-projects/fairway-sandbox`, `main` = the
FB-01 base commit. No human input from start to pushed branch.

| | |
|---|---|
| Result | all 12 steps `done`; branch `helmsman/20261218-042921-d1cee2` pushed to the sandbox |
| Draft PR | GitHub API blocked from this session, so the body went to [pr.md](pr.md) and a human opens it from the compare URL ([ADR 0004](../../../docs/adr/0004-h1-walking-skeleton-choices.md)) |
| Wall time | 141 s |
| Models | grooming `google/gemini-3.5-flash-lite` (1 call, 1,348 in / 241 out); developer `nvidia/nemotron-3.5-lightning-30b-a3b` (33 calls, 360,842 in / 8,761 out) |
| Cost | $0 (free tiers) |
| Agent tool calls | 33, 4 refused by policy ([tool-calls.jsonl](tool-calls.jsonl)) |
| **Fairway-Bench score** | **resolved: yes** (hidden tests 13/13, full suite 56/56); **CI-clean: no** (`ruff check` 3 errors, `ruff format` 2 files) ([score.json](score.json)) |

## What a reviewer would say about the patch ([agent.patch](agent.patch))

- The fix is right: a `model_validator` on `VesselPatch` rejects explicit
  nulls with 422, and omitted fields still mean "unchanged".
- The `if value is not None` guard added to the router is dead code once the
  validator exists.
- It left a scratch script (`services/risk-api/test_patch_null.py`) next to
  `tests/`. The policy refused to run it three times (only allowlisted
  commands run), but the file stayed in the diff.
- The new test is not formatted and has no newline at the end.
- It did not regenerate `openapi.json`. The gold patch did, but no test here
  required it.

## What changed in Helmsman because of this run

1. Step 9 now runs the target's full CI checks (pytest, ruff check, ruff format
   --check, mypy), so this patch would have gone back to the agent rather than
   becoming a PR.
2. A retry continues from the previous attempt with the failing commands'
   output, instead of starting over.
3. Fairway-Bench reports *CI-clean* next to *resolved*.
4. `run_command` accepts an `argv` the model sends JSON-encoded as a string
   (it did this twice). The policy checks the decoded list.
5. The PR body names the model and prompt version behind each step.

[decision-record.txt](decision-record.txt) is the `helmsman show` output for the run.
