# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

Tell your coding agent what you want to build, and dev-ready gives you a running FastAPI + React app set up for AI-assisted development.

## Quick start

1. Install the `dev-ready` skill into your coding agent, whichever way fits where you work. From a terminal:

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

   Or install it as a plugin straight from GitHub (`MoofonLi/dev-ready`) — handy in Claude Desktop and other app or IDE sessions. In Claude Desktop, open **Customize → Plugins**, choose **Add → Add marketplace → Add from a repository**, enter `MoofonLi/dev-ready`, then install `dev-ready` from the plugin list. Then use it in Claude Desktop's **Code** tab, which runs on your computer: regular chats and Cowork run in a sandbox that cannot reach your terminal, so dev-ready cannot create your project there. In Claude Code, Codex, and Antigravity, run the matching lines below; in IBM Bob, add the `MoofonLi/dev-ready` repository as a plugin source and install `dev-ready`.

```text
# Claude Code (inside a session)
/plugin marketplace add MoofonLi/dev-ready
/plugin install dev-ready@dev-ready

# Claude Code (from a terminal, where /plugin is unavailable, such as the VS Code extension)
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready

# Codex (then install dev-ready from the marketplace it adds)
codex plugin marketplace add MoofonLi/dev-ready

# Antigravity
agy plugin install https://github.com/MoofonLi/dev-ready
```

2. Open Claude Code, Claude Desktop (Code tab), Codex, Antigravity, or IBM Bob and say what you want in your own language:

> "Use dev-ready to build a client billing portal for small studios."

3. Run the two startup commands the agent gives you (`prestart.sh` and `docker compose watch`) and open `http://localhost:8000`.

## What the skill does for you

- Asks which language to use before anything else, keeps every message in it, and checks `uv`, Docker, and `git` before making changes.
- Asks a short, plain interview of seven questions, one at a time with a recommended answer — what you are building and whether it handles logins, payments, or personal data, where the project folder goes, how much you want to steer, the look, one bundle of optional helpers tailored to your app that a single "yes" confirms, and where you plan to deploy — then shows one pinned `uvx dev-ready` command for your approval.
- Scaffolds the project from a pinned, CI-verified commit and records your decisions in `AGENTS.md` under `## Project context` without ever storing secrets.
- Offers first-superuser configuration, runs your flow's setup, offers to align FastAPI Cloud's deployment branch when relevant, and offers an initial Git commit.
- Hands off the two startup commands, explains how to start with your chosen flow and links its guide in your language, reminds you to open a fresh agent session in the new folder, and points you to `/deploy` when you are ready to go live.

## What you get

- **Full-stack base**: Every generated project is FastAPI, React, PostgreSQL, and Docker Compose at a pinned commit of [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template), with React served on `:8000` and Mailpit for local email.
- **Agent setup**: `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`), canonical skills in `.agents/skills/`, and committed `.claude/skills` and `.bob/skills` symlinks to it, so Claude, Codex, Antigravity, and IBM Bob all read the same files.
- **Agent Guard Hooks**: One standard-library script, `.agents/hooks/guard.py`, wired into all four agents, blocks hand-edits to the generated frontend API client, stops `docker compose down -v` from wiping your database until you explicitly agree (Claude and Antigravity ask; Codex and IBM Bob block), and runs quick lint checks on the files changed during a turn before the agent finishes it.
- **Engineering Flow**: One structured development flow (`mattpocock`, `superpowers`, or `addyosmani`), `docs/architecture.md` and `docs/requirements.md` skeletons, and a situation-to-skill guide in the project's `README.md`.
- **Optional `--with` enhancements**: `security-audit`, `react-doctor`, `webapp-testing`, `caveman` (brief replies), `i-have-adhd` (structured, skimmable replies), `graphify` (a local code map), `frontend-design`, and `design-*` Design References when you ask for them. Every `design-*` reference automatically brings `frontend-design` with it, so a brand's look comes with the craft to apply it.
- **Built-in `deploy` skill**: A user-invoked `/deploy` skill that configures GitHub Secrets and Variables, runs pre-flight checks, verifies the live health check, and tags each release by date.

## Engineering Flows

- **`mattpocock`** (default) — Step-by-step skills you start yourself in one working session, from grilling an idea and writing a spec to TDD implementation and code review ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md)).
- **`superpowers`** — An agent-driven flow where the model moves from brainstorming and planning to parallel subagent execution and completion verification ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md)).
- **`addyosmani`** — An agent-driven flow covering upfront specification, incremental implementation, security and performance hardening, and launch readiness ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md)).

## Keeping skills up to date

Every generated file is yours to edit from day one. When a new version of dev-ready ships, first update the `dev-ready` skill itself, because it pins the dev-ready version it runs:

```bash
npx skills update dev-ready
```

If you installed it as a plugin, update the `dev-ready` plugin through your agent's plugin manager instead — for example `/plugin marketplace update dev-ready` in Claude Code.

Then ask your coding agent to run the `dev-ready` skill's update mode in your project: it refreshes untouched skills in `.agents/skills/`, shows a diff before changing any skill you edited, and never touches your application code, `.env`, or `## Project context`.

## Requirements

Python 3.12+ (with [uv](https://docs.astral.sh/uv/) recommended) and network access to `github.com` during generation. Docker is required to run the stack, and `git` is needed for commits, skill updates, and `/deploy` (`gh` is also needed for `/deploy`). Supported on macOS, Linux, and Windows via WSL.

## Advanced: use the CLI directly

If you already know the exact options you want, run the non-interactive CLI directly:

```bash
uvx dev-ready init my-app
```

See [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md) for `--dir`, `--flow`, `--with`, and exit codes.

## Contributing and license

See [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md) for repository development rules and commands, and report issues at [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues).

MIT — see [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) and [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md).
