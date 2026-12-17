# ADR 0002: How Fairway-Bench tasks are made and checked

- Status: Accepted
- Date: 2026-12-17

## Context

Helmsman's headline number is "resolved rate on Fairway-Bench". That number is
only worth something if every task is (a) solvable, (b) not already solved at the
starting point, and (c) judged by tests the agent cannot see. The plan says
tasks are "made by reverting finished commits", with 40 tasks split 15 bug /
15 feature / 5 refactor / 5 security, 8 of them in .NET.

## Decision

1. **One task = one Fairway commit** carrying two trailers:
   `Bench-Task: FB-NN` and `Bench-Category: bug|feature|refactor|security`.
   Its parent is the **base commit** the agent starts from.
2. **Split by path.** Files under a service's `tests/` directory become the
   **hidden tests** (their content at the task commit). Everything else is the
   **gold patch**. A task must touch exactly one service and at least one file
   on each side.
3. **Found by trailer, not hash.** `helmsman-bench extract` scans history and
   writes `tasks/<id>/{task.yaml, gold.patch, hidden_tests/}`. The hand-written
   `issue.md` (what the agent is given) sits next to them and is never
   regenerated.
4. **Validated mechanically.** `helmsman-bench validate` unpacks the base commit
   with `git archive` (no history), adds the hidden tests and requires them to
   **fail**, applies the gold patch and requires the hidden tests and the
   **full suite** to pass. A task that does not meet all three is reported
   invalid. H0 is done when 40 of 40 are valid.
5. **Bugs come from history, not from reverts of fixes alone.** Some feature
   commits deliberately ship a subtle defect with tests that don't catch it; a
   later commit fixes it with a regression test. That later commit is the bug
   task. This is how real repos accumulate bugs, and it means the base commit of
   a bug task contains a real, reachable defect.
6. **Hidden tests live only in helmsman.** The agent container mounts a
   checkout of Fairway at the base commit: the future commits (and so the hidden
   tests and gold patch) are not in it, and egress is limited to package
   registries.

## Alternatives considered

- **Reverse-apply fixes onto HEAD** (base = HEAD minus the fix). No history
  shaping needed, but every task would start from the same, newest codebase with
  one hole punched in it, and features that later code depends on can't be
  reverted cleanly.
- **Mine a real open-source repo** (SWE-bench style). More realistic code, but
  no .NET + Python service pair in the maritime domain, and no control over the
  task mix.
- **Write tasks without commits** (issue + tests only). Cheaper, but there would
  be no proof each task is solvable; the gold patch is that proof.
- **Pin tasks by hash.** Simpler extractor, but any rebase of Fairway would
  silently break the bench.

## Consequences

- The bugs are seeded by us. The README says so plainly; results are evidence of
  agent behaviour on a realistic codebase, not a claim about bugs in the wild.
- Fairway PRs must be merged with merge commits, never squashed
  (`fairway/CONTRIBUTING.md`).
- For .NET tasks the test project compiles as a whole, so "hidden tests" and
  "full suite" are the same run; a missing type in the base makes the whole
  project fail to build, which still counts as "hidden tests fail".
- Validation compares exit codes, not which tests failed. A task could in
  principle fail at base for an unrelated reason; the report keeps the last line
  of each run so a reviewer can check.
- The bench and helmsman repo are public, so the tasks may end up in future
  model training data. Treat results as an internal measurement, not a
  leaderboard.
