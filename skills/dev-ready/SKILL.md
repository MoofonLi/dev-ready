---
name: dev-ready
description: Interview a developer, scaffold and set up a FastAPI + React + PostgreSQL + Docker Compose project via the pinned dev-ready CLI, or update an existing dev-ready v1.0+ project's skills.
---

# dev-ready

Use this skill in two modes:

- **Create mode** (below) when scaffolding and setting up a new project.
- **Update mode** when the user asks to refresh or update an existing project's dev-ready skills — read `references/update.md` and follow its steps instead of running `init` over the project.

## Fixed project facts

Every dev-ready project uses FastAPI, React, PostgreSQL, and Docker Compose. Every dev-ready project has a frontend. The frontend is React. It is built into the backend and served by FastAPI at `http://localhost:8000` with Mailpit for local email. Every project receives `AGENTS.md`, `CLAUDE.md`, `.agents/skills/` (including the user-invoked `deploy` skill), and a committed `.claude/skills -> ../.agents/skills` symlink. Never ask the user to choose the web framework, frontend, database, or coding agent.

## Create mode procedure

Follow these 10 steps in order:

1. **Converse in the user's language.** Match the language of the user's request naturally; do not ask which language to speak unless the prompt leaves it genuinely unclear.
2. **Check prerequisites (`uv`, Docker, and `git`).** Verify which of `uv`, `docker` (`docker compose`), and `git` are installed (`git` is optional for generation itself, needed for an initial commit, skill updates, or `/deploy`; Docker is needed to run the stack; on Windows, run everything inside WSL). Tell the user clearly how to install anything missing, and never install tools silently.
3. **Interview the Must-Asks.** Resolve any unanswered items concisely (do not re-ask anything the user already stated):
   - **Name and destination** (`PROJECT_NAME` and `--dir`; occupied directories are allowed when top-level entries do not collide; never delete existing files).
   - **Sensitive data** — accounts, payments, or personal data → offer `security-audit` (`references/items.md`).
   - **How much they want to steer** — choose the Engineering Flow (`mattpocock`, `superpowers`, or `addyosmani`) by reading `references/flows.md` and quoting its `choose_when` criteria.
   - **Interface ambition and design language** — two independent choices from `references/items.md`: `frontend-design` for bespoke UI craft, and at most one matching `design-*` reference only when the user names a listed product (never guess a near-miss).
   - **React quality tooling** — offer `react-doctor` and `webapp-testing` (`references/items.md`), since every project ships a React frontend.
   - **Deployment Route** — ask where the app will be deployed: **FastAPI Cloud**, **Docker Compose on a Linux VM** (any provider — explain briefly that a VM on AWS, GCP, DigitalOcean, or similar counts as this route), **another platform** (explain briefly that container platforms and Vercel are unsupported), or **undecided**.
4. **Propose one command and wait for confirmation.** Summarize the resolved choices and show the exact pinned CLI command (`uvx dev-ready==1.1.0 init ...`). Wait for explicit approval before executing it.
5. **Run the pinned CLI command.** Execute the approved command once:

```bash
uvx dev-ready==1.1.0 init my-app
```

```bash
uvx dev-ready==1.1.0 init billing-portal --flow mattpocock --with security-audit,react-doctor,design-stripe
```

```bash
uvx dev-ready==1.1.0 init studio-web --dir ./apps/studio-web --flow superpowers --with frontend-design,webapp-testing
```

   Treat only exit `0` as success (`2` invalid arguments, `3` tarball fetch failed, `4` destination collision, `5` verification/symlink failure). Never delete user files on failure.
6. **Fill `## Project context` in the generated `AGENTS.md`.** Follow `references/project-context.md` to record what is being built, who it is for, sensitive data, the chosen flow and why, the design reference, the Deployment Route, and the communication language (plus response-style preference if stated). Never write a password, secret, or API key into `AGENTS.md`.
7. **Offer superuser setup before first start.** Follow `references/setup.md`: offer to update `FIRST_SUPERUSER` and `FIRST_SUPERUSER_PASSWORD` in `.env` before `prestart.sh` runs, explaining that the superuser is created on first start and looked up by email.
8. **Run the selected flow's setup.** Follow `references/setup.md`: `mattpocock` hands off to the generated `setup-matt-pocock-skills` skill if tracker/domain customization is wanted; `superpowers` and `addyosmani` have no extra setup step.
9. **Offer initial Git repository setup and FastAPI Cloud branch alignment.** Follow `references/setup.md`: if `.git` is absent, offer `git init` (only with consent); if the Deployment Route is FastAPI Cloud, offer to align `.github/workflows/deploy.yml`'s push branch with the repository's actual default branch (only with consent); then offer an initial commit.
10. **Hand off first-start commands, session reload, and `/deploy`.** Give the first-start commands:
    - `docker compose run --rm backend bash scripts/prestart.sh`
    - `docker compose watch` (app at `http://localhost:8000`, Mailpit at `http://localhost:8025`)
    Tell the user to open a **new agent session** inside the generated project directory so its `.agents/skills/` and `.claude/skills` load cleanly. Then tell the user: when you are ready to go live, type `/deploy`.
