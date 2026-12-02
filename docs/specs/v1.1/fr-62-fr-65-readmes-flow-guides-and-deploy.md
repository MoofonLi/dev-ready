# FR-62 – FR-65 — v1.1: four-language READMEs, Flow Guides, `wayfinder`, and a built-in `deploy` skill

Status: **Draft**. It waits for Moofon's acceptance. Implementation starts only when this line reads **Accepted**.

Version: v1.1.0 · Branch: `v1.1` · Review base: the commit that adds this file.

Governing decisions: **ADR-033** (READMEs and Flow Guides) and **ADR-034** (`deploy` skill). Read both first. ADR-016 (as amended), ADR-023, ADR-002, ADR-008, ADR-009, ADR-022, and ADR-032 remain binding.

## Problem Statement

v1.0 made the Generation Skill the way into dev-ready, but the README still reads as if the CLI were. It opens with a command, then a technical table, then Flow Selection Criteria copied from the manifest in internal vocabulary ("chain entry", "invocation"). Only English and a non-equivalent Traditional Chinese overview exist. Once a project is generated, nothing tells the user which of their flow's skills to run for the situation in front of them. Nothing helps them put the app online either. `mattpocock` has no shipping step at all. The other two flows ship generic steps that do not know this stack. Upstream's FastAPI Cloud workflow also deploys only from `master`, while new repositories usually use `main`, and that fails silently. The vendored `setup-matt-pocock-skills` already refers to `/wayfinder`, which projects do not contain.

## Solution

- **README.** dev-ready's README becomes a short, user-journey README in English, French, Simplified Chinese, and Traditional Chinese, all full translations. They stay in step through a rule and a structure test. PyPI renders the English one.
- **Flow Guides.** Each Engineering Flow gets a Flow Guide in the same four languages. It maps one shared set of development situations to that flow's skills. The English table also appears in each generated project's README, so the agent can use it to route.
- **`wayfinder`.** `mattpocock` projects gain `wayfinder` and the `research` skill it delegates to.
- **`deploy`.** Every project gains a user-invoked `deploy` skill. The Generation Skill asks where the project will be deployed and records the answer. `/deploy` then configures production secrets, checks, deploys, health-checks, and tags.

## User Stories

1. As a developer landing on the GitHub repo, I want the first screen to tell me to install a skill and talk to my agent, so that I start the way dev-ready is meant to be used.
2. As a French, Simplified Chinese, or Traditional Chinese reader, I want the full README in my language, so that I understand everything an English reader does.
3. As any reader, I want a language switcher at the top of every README, so that I can move between languages in one click.
4. As a PyPI visitor, I want the PyPI page to show the same README with working links, so that I am not sent to broken relative paths.
5. As a reader choosing a flow, I want one plain sentence per flow and a link to its Flow Guide, so that I am not asked to parse manifest vocabulary.
6. As a user mid-project, I want a table that tells me which skills to run for a tiny change, a feature, a huge vague goal, a bug, or a deployment, so that I do not have to remember every skill.
7. As a user comparing flows, I want all three Flow Guides to list the same situations, so that I can see how each flow handles the same work.
8. As a user who is unsure, I want to be told to ask my agent, which reads the same table in my project, so that routing works inside the project.
9. As a `mattpocock` user with a goal too big for one session, I want `/wayfinder` available, so that I can chart decisions before specifying.
10. As a `mattpocock` user, I want `/research` present, because `wayfinder` sends research subagents to it.
11. As a maintainer, I want a test that fails when a translation's structure, commands, or links drift from English, so that translations cannot silently rot.
12. As a maintainer, I want a test that fails when a Flow Guide names a skill the project does not contain, so that guides never send users to missing skills.
13. As a user creating a project, I want the skill to ask where I plan to deploy, so that deployment fits the project from day one.
14. As a user choosing FastAPI Cloud, I want the skill to offer to align `deploy.yml` with my real default branch, so that pushes actually deploy.
15. As a user who has not decided, I want "undecided" to be a valid answer, so that I am not forced to choose early.
16. As a user, I want `/deploy` to read my recorded route instead of asking again, so that setup is not repeated.
17. As a first-time deployer, I want `/deploy` to list the exact Secrets and Variables my route needs and set them with `gh secret set` after I confirm, so that I do not dig through workflow files.
18. As a security-conscious user, I want generated production secrets created on my machine and never written to a file or shown in the conversation, so that they do not leak.
19. As a user, I want `/deploy` to refuse `changethis` placeholders for production values, so that I do not ship defaults.
20. As a user, I want `/deploy` to check tests, lint, CI status, and pending migrations before deploying, so that I do not ship a broken build.
21. As a user, I want `/deploy` to poll the health check after deploying and report the result, so that I know the app is up.
22. As a user, I want each successful deployment tagged by date, such as `v2026.12.02` or `v2026.12.02.2`, so that I can tell what is live and roll back to a known point.
23. As a user whose deployment failed, I want rollback instructions to the previous tag, so that I can recover.
24. As a user in a model-driven flow, I want the agent never to deploy unless I type `/deploy`, so that nothing goes live by surprise.
25. As a user who insists on Cloud Run, Render, Vercel, or similar, I want `/deploy` to warn that dev-ready does not recommend or test that platform and then still help on my confirmation, so that I keep the choice.
26. As a Vercel user, I want to be told the architecture must change, so that I understand the cost.
27. As a v1.0 project owner, I want Update Mode to bring in `deploy`, `wayfinder`, and `research` as new skills, so that I get them without regenerating.
28. As a maintainer, I want the `deploy` skill's claims about upstream (workflow triggers, required Secrets and Variables, health URL) checked by the stack-facts guard, so that an upstream change fails the bump PR.
29. As a new user finishing setup, I want the Generation Skill's last step to mention `/deploy`, so that I know it exists.

## Requirements

### FR-62 — Four-language README (ADR-033)

1. Files:
   - `README.md` (English, the source)
   - `README.fr.md`
   - `README.zh-CN.md`
   - `README.zh-TW.md`

   Each translation is a full, paragraph-for-paragraph translation. Delete `README-pypi.md` and point `pyproject.toml`'s `readme` at `README.md`.
2. Every README's first line after the title and badges is the switcher `English | Français | 简体中文 | 繁體中文`. The current language is bold and unlinked. The others are absolute GitHub links.
3. All links in all four READMEs are absolute (`https://github.com/MoofonLi/dev-ready/blob/main/...`), so they work on PyPI.
4. Section order:
   1. title, badges, and the switcher
   2. a one-sentence description: tell your coding agent what you want to build, and dev-ready gives you a running FastAPI + React app set up for AI-assisted development
   3. **Quick start** in three steps:
      - `npx skills add MoofonLi/dev-ready --skill dev-ready`
      - open Claude Code or Antigravity and say what you want, with an example sentence written as a quote in the README's language, not in a code block
      - start the app with the two commands the agent gives you and open `http://localhost:8000`
   4. **What the skill does for you**: about five bullets condensing the Generation Skill procedure, including the deployment question
   5. **What you get**: stack, agent setup (`AGENTS.md`, `CLAUDE.md`, `.agents/skills/`, the `.claude/skills` link), the Engineering Flow, optional `--with` items, and the `deploy` skill, as short bullets with no table
   6. **Engineering Flows**: one plain sentence per flow, each linking to its Flow Guide. No verbatim `choose_when`.
   7. **Keeping skills up to date**: ask your agent to run the dev-ready skill's update mode
   8. **Requirements**
   9. **Advanced: use the CLI directly**: one command plus a link to `docs/cli-spec.md`
   10. **Contributing and license**: a link to `AGENTS.md` for development, plus the license links
5. The README carries no CLI flag tables, exit codes, or development commands beyond step 9's single command.
6. `scripts/check_stack_facts.py` keeps its README stack-sentence claim on `README.md` only. The `README-pypi.md` claim is removed. Translations are not claim-checked, because the structure test covers them.
7. Flow Selection Criteria (`choose_when`) are no longer rendered in the README. Remove the README entries from the repeated-flow-surface test. The Generation Skill's `references/flows.md` keeps quoting them verbatim.

### FR-63 — Flow Guides (ADR-033)

1. For each flow id (`mattpocock`, `superpowers`, `addyosmani`) create `docs/flows/<flow-id>/README.md` plus `README.fr.md`, `README.zh-CN.md`, and `README.zh-TW.md`. They use the same switcher line and absolute-link rule as FR-62.
2. Each guide contains:
   - a short introduction to the flow: who wrote it, whether its steps are user-invoked or model-invoked, and its main chain
   - a situation table with columns **Situation**, **Suggested skills**, and **Why**
3. The situation rows are the same, in the same order, in all three flows:
   1. Tiny change / single behaviour (requirements fully clear)
   2. Feature that fits in one session
   3. Feature that spans several sessions
   4. Huge or very ambiguous goal
   5. Bug or performance regression
   6. First deployment
   7. Every later deployment
   8. Not sure which path to take
4. Cell rules:
   - The "Suggested skills" cell names skills as `/skill-id`, joined by `→`.
   - It names only skills a generated project with that flow contains, including `deploy` (and, for `mattpocock`, `wayfinder` and `research`).
   - Where a flow has no dedicated skill for a situation, say so plainly and name the closest skill. Do not invent steps.
   - Rows 6 and 7 use `/deploy`. In model-driven flows, the cell says the user types `/deploy` after the flow's own finishing step (`finishing-a-development-branch`, `shipping-and-launch`).
   - Row 8 says: ask your agent; it reads this table in your project's README.
   - No external citation markers.
5. Starting points for `mattpocock`, refined against the vendored skills during implementation:
   - tiny change: `/tdd → /code-review`
   - one-session feature: `/grill-with-docs → /implement`
   - multi-session feature: `/grill-with-docs → /to-spec → /to-tickets → /implement` per ticket
   - huge or ambiguous: `/wayfinder → /to-spec →` the main flow
   - bug: `/diagnosing-bugs → /tdd → /code-review`
6. The generated project's README flow section is replaced by the selected flow's one-paragraph introduction plus the English situation table, rendered from the same source as the English Flow Guide so the two cannot disagree. The separate `docs/agents/issue-tracker.md`, `triage-labels.md`, and `domain.md` for `mattpocock` stay.
7. `README.md`'s Engineering Flows section links to each English Flow Guide. Each translated README links to the Flow Guide in its own language.

### FR-64 — `wayfinder` and `research` for `mattpocock`

1. Add `skills/engineering/wayfinder` and `skills/engineering/research` from `mattpocock/skills` at the existing pin (`ed37663…`) to the vendored entry and to the `mattpocock` flow's shipped skills. They are byte-identical snapshots under FR-16. Update THIRD_PARTY_NOTICES through the existing sync.
2. They are not chain entries. The Flow Chain is unchanged. They are tools the Flow Guide routes to.
3. Do not add `ask-matt` (decided 2026-12-02: it routes to eight skills dev-ready does not ship).

### FR-65 — The `deploy` skill and the Deployment Route (ADR-034)

1. Every generated project contains a dev-ready-authored, English `.agents/skills/deploy/` skill, regardless of flow or `--with`. It is part of Overlay Infrastructure. Its frontmatter disables model invocation.
2. **Generation Skill changes** (`skills/dev-ready/`):
   1. Add a Must-Ask, **Deployment Route**, with the options FastAPI Cloud, Docker Compose on a Linux VM (any provider), another platform, and undecided. Explain briefly that a VM on AWS, GCP, or similar counts as the VM route, and that container platforms and Vercel are unsupported.
   2. Record the route in Project Context. Update `references/project-context.md`.
   3. If the route is FastAPI Cloud, after generation and git setup, offer to align `deploy.yml`'s push branch with the repository's actual default branch. Change it only with consent. Put this in `references/setup.md`.
   4. The final hand-off adds one line: when you are ready to go live, type `/deploy`.
3. **First run of `/deploy`** (setup):
   - Read the Deployment Route from Project Context. If it is missing or "undecided", ask then, and record the answer.
   - Verify `gh` is installed and authenticated and that the repository has a GitHub remote. If not, explain how to fix it and stop.
   - List the Secrets and Variables the route's workflow needs, grounded in that workflow file. Offer to set them with `gh secret set` / `gh variable set`. Generate secret values on the user's machine and pipe them directly, never writing them to a file or showing them. Values the user must supply (domain, SMTP, Sentry DSN) are asked for. A `changethis` value is refused for production.
   - FastAPI Cloud: align the push branch if not yet done (with consent).
   - VM route: explain the self-hosted runner requirement and point to `deployment-docker-compose.md`.
4. **Every `/deploy`:**
   - Pre-flight checks:
     - working tree clean
     - backend and frontend tests and lint pass (the commands in `AGENTS.md`)
     - CI is green for the commit being deployed
     - any model change has a migration
   - Trigger: FastAPI Cloud deploys on push, so confirm the run started. VM uses `gh workflow run` on the Docker Compose workflow.
   - Watch the run, then poll the production health check (`/api/v1/utils/health-check/` on the deployed domain) with a bounded retry.
   - On success, create and push the tag `vYYYY.MM.DD`. Append `.N` for the Nth deployment that day, counting existing tags. Do not write a CHANGELOG.
   - On failure, report what failed and explain how to redeploy the previous tag.
5. **Unsupported platforms:**
   - Before helping, state that dev-ready does not recommend the platform, that it is untested by dev-ready, that CI does not verify it, and that help is best-effort from the platform's own documentation. Proceed only on explicit confirmation.
   - For Vercel, add that the app's architecture must change, because Vercel does not run a long-lived FastAPI server with PostgreSQL.
6. The skill's statements about upstream join `scripts/check_stack_facts.py` (ADR-023):
   - each route's workflow file exists
   - `deploy.yml`'s push branch
   - the Secrets and Variables each workflow reads
   - the health-check path

   An upstream change must fail the guard.
7. Update Mode needs no change: `deploy`, `wayfinder`, and `research` arrive as new skills.

### Repository updates (all FRs)

- `AGENTS.md`:
  - The English-only hard rule now names the README and Flow Guide translation sets as the only non-English authored files.
  - Add the rule: a change to an English README or Flow Guide updates its three translations in the same commit.
  - Update the current phase.
- `docs/requirements.md`: add FR-62–FR-65.
- `docs/roadmap.md`:
  - Record v1.1.
  - Add "container platforms (Cloud Run, App Runner, Render, Railway, Fly.io) as supported Deployment Routes" under known candidates.
- `docs/architecture.md`: module table and Overlay Infrastructure, if affected.
- `CHANGELOG.md`: a `1.1.0` entry (Added and Changed), written for users.
- Delete the old `README.zh-TW.md` content and replace it with the full translation.

## Implementation Decisions

- The Flow Guide situation table has one source per flow, in English, which feeds both `docs/flows/<flow-id>/README.md` and the generated project's README flow section. Choose a source location consistent with how flow conventions are rendered today. The generated README and the repository guide must not be able to disagree.
- The `deploy` skill is an overlay template owned by dev-ready, like `AGENTS.md`, not a vendored snapshot. It is rendered unconditionally, and its content stays free of project-specific values. It reads the route and domain from Project Context and the workflows at runtime.
- The Generation Skill stays under its ~150-line `SKILL.md` budget. Detail goes in `references/`.
- Generation itself never edits upstream files. The branch alignment is an agent action after generation, with consent.

## Testing Decisions

Test external behaviour at the existing seams: the repository-hygiene tests, `generate()` into `tmp_path` with the fetch stubbed, overlay rendering, the Generation Skill contract test, and `check_stack_facts` tests. No network in unit tests.

New tests:
- **README set structure:** the four READMEs have equal heading counts, byte-identical fenced code blocks, identical link-target lists, and the switcher line, and every link is absolute. The same check runs on each flow's four Flow Guides.
- **Flow Guide situations:** all three English guides have the same eight situation rows in order, and every `/skill-id` named exists in that flow's generated `.agents/skills/` (plus `deploy`).
- **Generated README:** the generated README's situation table equals the English Flow Guide's table for the selected flow.
- **`deploy` everywhere:** a project generated with each flow contains `.agents/skills/deploy/SKILL.md` with model invocation disabled.
- **`wayfinder` and `research`:** present for `mattpocock`, absent for the other flows. The vendored drift guard covers their bytes.
- **Generation Skill contract:** the Must-Asks include the Deployment Route, the Project Context template has a route field, and the final hand-off mentions `/deploy`.
- **Stack facts:** each new `deploy` claim fails the guard when the corresponding upstream fact is altered in a fixture.
- `pyproject.toml`'s `readme` is `README.md`, and `README-pypi.md` does not exist.

## Implementation order

Each step ends with `uv run pytest` and `uv run ruff check .` green and is one Conventional Commit on `v1.1`, made by the implementer without asking. The implementer never pushes or touches `main`. The reviewing session merges and pushes after review (see `AGENTS.md`).

1. **FR-62:** four-language README, `README-pypi.md` removed, structure test. `docs: four-language README for v1.1`
2. **FR-63:** Flow Guides in four languages, the generated README flow section, tests. `feat: Flow Guides for every Engineering Flow`
3. **FR-64:** vendor `wayfinder` and `research`. `feat: ship wayfinder and research with the mattpocock flow`
4. **FR-65:** the `deploy` skill, Generation Skill route question, stack-facts claims, tests. `feat: built-in deploy skill and Deployment Route`
5. Repository updates: `AGENTS.md`, requirements, roadmap, architecture, CHANGELOG. `docs: record v1.1 in repository docs`

A hard bug means stop and report. Do not grind, and do not relax a guard to get green.

## Out of Scope

- First-class support for container platforms or Vercel (recorded as a roadmap candidate).
- `ask-matt` and the other unshipped `mattpocock/skills` skills.
- Translating anything other than the README and Flow Guides. CLI output, generated files, `docs/`, and the skill all stay English.
- A CHANGELOG or semantic versioning in generated projects.
- Changing any vendored skill's content, or bumping the `mattpocock/skills` pin.
- Publishing the release. That is a separate `release` run after review.

## Review checklist (for the reviewing session)

- [ ] Four READMEs exist, all links absolute, switcher correct; `README-pypi.md` gone; PyPI `readme` is `README.md`.
- [ ] The README follows the 10-section journey order with no flag tables or verbatim `choose_when`.
- [ ] Twelve Flow Guide files exist (three flows × four languages), all with the same eight situations, naming only shipped skills.
- [ ] A generated project's README carries the English situation table for its flow, identical to the guide.
- [ ] `mattpocock` projects contain `wayfinder` and `research`, and the vendored drift check passes.
- [ ] Every generated project contains a user-invoked `deploy` skill. Read it in full: route handling, secret hygiene, pre-flight, health poll, date tag, rollback, and unsupported-platform warning.
- [ ] The Generation Skill asks the Deployment Route, records it, offers the FastAPI Cloud branch alignment with consent, and mentions `/deploy`.
- [ ] The stack-facts guard covers every `deploy` claim about upstream.
- [ ] `AGENTS.md`'s language rule and translation rule are updated. ADR index links resolve.
- [ ] Generate one real project, run the Docker verification, and inspect `deploy` against the real workflow files.
