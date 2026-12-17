# Fairway-Bench

40 tasks built from the history of
[Fairway](https://github.com/job-ready-projects/fairway) (a FastAPI risk API and
a .NET 8 AIS worker). Helmsman is scored on how many it resolves: an issue goes
in, a draft PR comes out, and hidden tests decide.

| Category | Python | C# | Total |
|---|---|---|---|
| bug | 12 | 3 | 15 |
| feature | 12 | 3 | 15 |
| refactor | 4 | 1 | 5 |
| security | 4 | 1 | 5 |
| **all** | **32** | **8** | **40** |

Latest validation: [`reports/validation.md`](reports/validation.md).

## Layout

```
bench.yaml               how to set up and test each Fairway service
tasks/FB-NN/
  issue.md               what the agent is given (hand-written)
  task.yaml              base and gold commits, files, category, language
  gold.patch             the reference solution (source only)
  hidden_tests/          tests the agent never sees, at their gold version
reports/                 validation report (Markdown + JSON)
```

Everything except `issue.md` is generated. Design and trade-offs:
[ADR 0002](../../docs/adr/0002-fairway-bench-design.md).

## Commands

```bash
git clone https://github.com/job-ready-projects/fairway ../fairway
uv run helmsman-bench extract  --repo ../fairway      # regenerate tasks from Bench-Task commits
uv run helmsman-bench validate --repo ../fairway      # base fails, gold passes, for every task
uv run helmsman-bench validate --repo ../fairway --only FB-07,FB-25
```

Validation needs `uv` and the .NET 8 SDK.

## Honest notes

- **The bugs are seeded.** Fairway was written for this benchmark. Some feature
  commits ship with a subtle defect that a later commit fixes; the fix is the
  bug task. The defects are the ordinary kind (an off-by-one month, an unescaped
  `LIKE`, a missing ownership check), but we chose them.
- **Tasks are not independent.** Each starts from its own base commit, so later
  tasks see a bigger codebase, as in a real repo.
- **Public data.** These tasks are public and may appear in future training
  data.
