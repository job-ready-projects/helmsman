# Helmsman

Labelled GitHub issue in, reviewed **draft** pull request out. A twelve-step
pipeline where the model proposes and deterministic code decides, measured on
a 40-task benchmark. Humans merge; the agent never does.

Status: **H1** walking skeleton: one issue goes to a draft PR unattended
([first run](evals/runs/h1-first-run/README.md)). Gates and evals arrive in H2 and H3.

- Plan: [`docs/PLAN.md`](docs/PLAN.md)
- Where to pick up: [`docs/HANDOFF.md`](docs/HANDOFF.md)
- Evidence per job qualification: [`docs/SCORECARD.md`](docs/SCORECARD.md)
- Benchmark: [`evals/fairway_bench/`](evals/fairway_bench/README.md)
- Decisions: [`docs/adr/`](docs/adr/)

```bash
uv sync
uv run pytest -q                       # 94 tests
uv run helmsman run --issue-file evals/fairway_bench/tasks/FB-01/issue.md
uv run helmsman show <run id>          # the decision record
uv run helmsman-bench score --repo ../fairway --task FB-01 --patch .helmsman/runs/<run id>/agent.patch
```
