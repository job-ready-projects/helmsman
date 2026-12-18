# ADR 0001: Three repositories, not a monorepo

- Status: Accepted (Thang created the fairway and helmsman repos, 2026-12-17)
- Date: 2026-12-17

## Context

There are three things to build: Fairway (the target codebase the agent works
on), Helmsman (the issue-to-PR pipeline) and Shipyard (the SDK and platform
extracted from Helmsman). Fairway-Bench (gold patches, issue texts, hidden
tests) also needs a home.

Constraints that drive the choice:

1. Helmsman acts on Fairway through GitHub: webhooks, labelled issues,
   CODEOWNERS, draft PRs, push-triggered re-indexing. Those are per-repository
   concepts.
2. The agent container gets a shallow checkout of the target at a base commit.
   Hidden tests and gold patches must not be anywhere it can mount.
3. Fairway's commit history is the raw material for Fairway-Bench, so it must
   read as the history of one product.
4. Shipyard's claim is "reusable framework". The evidence is a second consumer
   installing it as a package.
5. A reviewer spends minutes, not hours. Each repo's README must stand alone.

## Decision

Three repositories, created only when needed:

| Repo | Contents | Created |
|------|----------|---------|
| `fairway` | `services/risk-api` (Python), `services/ais-ingest` (.NET 8), its own ADRs, OpenAPI spec, CI | H0 |
| `helmsman` | Orchestrator, agents, prompts, retrieval, infra (Bicep), evals including `evals/fairway_bench/` (gold patches, issue texts, hidden tests), and the portfolio docs: `docs/PLAN.md`, `SCORECARD.md`, `TRACEABILITY.md`, ADRs | H0 |
| `shipyard` | Python SDK, `agent.yaml` schema, eval-gate action, Backstage plugin (TypeScript), observability MCP server, the two extra agents, enablement kit | S1 |

Fairway-Bench lives inside `helmsman`, not in its own repo. The agent container
only ever mounts a checkout of `fairway`, so the separation in constraint 2
holds, and the benchmark stays next to the harness that runs it.

## Alternatives considered

**One monorepo.** Simplest to set up and one link to share. Rejected: the agent
would open PRs against the repo that contains its own source, prompts, gold
patches and hidden tests. Keeping those out of the checkout would need sparse
checkouts and path rules whose only job is to undo the monorepo. Fairway's
history would be interleaved with Helmsman's, which makes "revert a finished
commit" tasks noisy. CODEOWNERS and webhook scoping would be muddier too.

**Four repos (separate `fairway-bench`).** Cleanest isolation and the benchmark
could be reused by another harness. Rejected for now: one more repo for a
reviewer to find, and no second harness exists. Cheap to split out later
because the directory is self-contained.

**Two repos (Shipyard inside Helmsman).** Fewer repos, but the SDK would be
imported by path, which weakens the "reusable" evidence, and the Backstage
TypeScript workspace would sit awkwardly inside a Python service repo.

## Consequences

- Hidden tests are public if `helmsman` is public. The agent cannot reach them
  (egress is limited to package registries), but a reader should know the
  benchmark is not secret from future model training. Recorded as a limitation
  in the eval report.
- Cross-repo changes (for example an SDK change plus the Helmsman change that
  uses it) take two PRs. Accepted: that is the real cost of a shared framework
  and worth showing.
- The scorecard and traceability matrix live in `helmsman` because it carries
  all the essential qualifications; `shipyard` links back to them.
