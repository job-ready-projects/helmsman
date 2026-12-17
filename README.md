# Helmsman

Labelled GitHub issue in, reviewed **draft** pull request out. A twelve-step
pipeline where the model proposes and deterministic code decides, measured on
a 40-task benchmark. Humans merge; the agent never does.

Status: **H0** (target codebase and benchmark). The pipeline itself starts at H1.

- Plan: [`docs/PLAN.md`](docs/PLAN.md)
- Where to pick up: [`docs/HANDOFF.md`](docs/HANDOFF.md)
- Evidence per job qualification: [`docs/SCORECARD.md`](docs/SCORECARD.md)
- Benchmark: [`evals/fairway_bench/`](evals/fairway_bench/README.md)
- Decisions: [`docs/adr/`](docs/adr/)

```bash
uv sync
uv run pytest          # tests for the bench tooling
uv run helmsman-bench --help
```
