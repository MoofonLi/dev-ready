# ADR-034: Every generated project ships a user-invoked `deploy` skill

- Status: **Accepted** (2026-12-02, CEO Moofon), from the `grill-with-docs` session of 2026-12-02. Targets v1.1.0. Spec: [docs/specs/v1.1/fr-62-fr-65-readmes-flow-guides-and-deploy.md](../specs/v1.1/fr-62-fr-65-readmes-flow-guides-and-deploy.md).
- Amends: ADR-032 (generated projects again carry one dev-ready-authored skill; the Generation Skill gains a deployment question).
- Binding: ADR-016 (the skill is English), ADR-023 (its claims about upstream are drift-guarded), and ADR-002/ADR-022 (generation still leaves upstream files byte-for-byte as pinned).

## Context

A generated project is an app, and for an app "releasing" means putting a new version online, not publishing a package. The three Engineering Flows cover shipping unevenly. `addyosmani` has `shipping-and-launch` and `superpowers` has `finishing-a-development-branch`, both generic, and `mattpocock` has nothing. None of them knows this stack's specifics:
- Production secrets live in GitHub Secrets and Variables, never in `.env` (which Git ignores since [ADR-042](adr-042-local-secrets-and-test-only-route.md)).
- Migrations run through `prestart.sh`.
- There are two upstream routes, `deploy.yml` (FastAPI Cloud) and `deploy-docker-compose.yml` (self-hosted runner on a VM).
- The health check lives at `/api/v1/utils/health-check/`.
- At the pinned commit, `deploy.yml` deploys only on pushes to `master`, while new repositories usually default to `main`. That mismatch fails silently.

v1.0 deleted the last dev-ready-authored skill in generated projects (`setup-project`, ADR-026) because it was one-shot setup. Deployment is a recurring core capability of the app.

## Decision

- **Every generated project contains a dev-ready-authored `deploy` skill**, regardless of the selected Engineering Flow or `--with` items. It is English and is refreshed by the Generation Skill's Update Mode like any other skill.
- **User-invoked only.** The skill's frontmatter disables model invocation. The agent never starts a deployment on its own, even in model-driven flows. Flow Guides end with "type `/deploy`".
- **Deployment Route.** The two supported routes are upstream's: **FastAPI Cloud** and **Docker Compose on a Linux VM**. The VM route covers a VM from any provider (EC2, Compute Engine, DigitalOcean, …). Container platforms (Cloud Run, App Runner, Render, Railway, Fly.io) and Vercel are **unsupported but not refused**. The skill says dev-ready does not recommend them, that dev-ready does not test them, that CI does not verify them, and that its help is best-effort from the platform's own documentation (for Vercel, that the architecture must change). It proceeds only after the user confirms.
- **Choose the route early, configure late.**
  - The Generation Skill asks for the Deployment Route during its interview (FastAPI Cloud, VM, other, undecided) and records it in Project Context. When the route is FastAPI Cloud, it aligns `deploy.yml`'s push branch with the project's actual default branch, with the user's consent.
  - `/deploy` reads the recorded route and handles everything that needs a GitHub repository and production values: Secrets and Variables (generated on the user's machine, passed to `gh secret set`, and never written to a file or echoed), the branch alignment if not yet done, and pre-flight checks.
- **Every deployment:**
  - pre-flight: tests and lint pass, CI is green, migrations are accounted for
  - trigger the deployment, or confirm the automatic one started
  - poll the health check
  - on failure, explain how to roll back to the previous tag
- **Date-based tags.** Each successful deployment is tagged `vYYYY.MM.DD`, with `.N` appended for the Nth deployment of the same day. There is no CHANGELOG.

## Considered options

- **Port dev-ready's own `release` skill.** Rejected: it publishes a Python package to PyPI, which an app does not do.
- **Make it an optional `--with` item, or flow-specific.** Rejected: every project is deployable, and the gap is in the stack, not the flow.
- **Model-invocable.** Rejected: deployment is outward-facing and hard to undo, and model-driven flows would reach it unprompted.
- **Rewrite `deploy.yml`'s branch at generation time.** Rejected: upstream files stay as pinned, and the right branch is only known once the repository exists.
- **Semantic version tags.** Rejected: app versions are for rollback, not for consumers judging compatibility, and semver adds a question to every deployment.
- **Full first-time setup inside the Generation Skill.** Rejected: at generation time there is no GitHub repository to hold secrets and no production values yet.

## Consequences

- Generated projects carry one more always-on skill, and Overlay Infrastructure grows accordingly.
- The `deploy` skill's statements about upstream (route workflows, required Secrets and Variables, branch trigger, health URL) join the stack-facts drift guard. An upstream change fails the bump PR rather than misleading a deployer.
- v1.0 projects receive `deploy` through Update Mode as a new skill.
