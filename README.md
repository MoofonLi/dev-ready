# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

Tell your coding agent what you want to build, and dev-ready gives you a running FastAPI + React app set up for AI-assisted development.

## Quick start

1. Install the `dev-ready` skill. Pick one way per agent: installing both gives you the skill twice.

**Claude Code** (also the **Code** tab in Claude Desktop)

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

Inside a Claude Code session, `/plugin marketplace add MoofonLi/dev-ready` and `/plugin install dev-ready@dev-ready` do the same.

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

Then install `dev-ready` from the marketplace it adds.

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**IBM Bob**: add the `MoofonLi/dev-ready` repository as a plugin source and install `dev-ready`.

**Any other agent** (from a terminal; needs [Node.js](https://nodejs.org/), which provides `npx`)

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. Open your AI tool and say what you want in your own language. In Claude Desktop, use the **Code** tab: regular chats and Cowork run in a sandbox that cannot reach your computer.

> "Use dev-ready to build a client billing portal for small studios."

3. Run the two commands the AI gives you to start the app (`prestart.sh` and `docker compose watch`), then open `http://localhost:8000` in your browser.

## What the skill does for you

- Asks which language you want to talk in, and sticks to it. Before it changes anything, it checks that the tools it needs (`uv`, Docker, and `git`) are on your computer.
- Asks seven short questions, one at a time, each with a suggested answer: what you are building (and whether it handles logins, payments, or personal data), where the project folder goes, how much you want to steer the AI, how the app should look, which extra helpers to add, and where the app will go live. Then it shows you the one command it will run and waits for your OK.
- Creates the project from a tested, fixed version of the template, and writes your choices into `AGENTS.md` so every later AI session knows them. It never saves passwords or keys there.
- Helps you set up the first admin account, finishes the setup for your chosen way of working, and offers to save a first version with Git.
- Ends with the two commands that start your app, explains how to begin working with the AI, links the guide for your way of working in your language, and tells you to type `/deploy` when you are ready to go live.

## What you get

- **A working app**: Every generated project is FastAPI, React, PostgreSQL, and Docker Compose at a pinned commit of [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template): a Python backend, a React website, and a database, all started with Docker. It opens at `http://localhost:8000`, and Mailpit catches the app's emails while you test.
- **Ready for every AI coding tool**: Claude, Codex, Antigravity, and IBM Bob all read the same instructions (`AGENTS.md`) and the same skills (`.agents/skills/`, also linked as `.claude/skills` and `.bob/skills`).
- **Safety rails for the AI**: One small script, `.agents/hooks/guard.py`, stops three common AI mistakes: hand-editing code that should be generated, wiping your database with `docker compose down -v` without your OK (Claude and Antigravity ask you; Codex and IBM Bob refuse), and finishing a turn without checking the files it just changed.
- **A way of working with the AI**: one of three Engineering Flows (below), starter documents for what you are building (`docs/requirements.md`) and how it is built (`docs/architecture.md`), and a table in the project's `README.md` that tells you which skill to use when.
- **Optional helpers**: security checks, automatic screen checks, testing in a real browser, brief or skimmable answer modes, a code map, and a polished look or the look of a well-known product. The interview suggests the ones that fit your app, and picking a product's look brings the design craft with it.
- **Going live with one command**: type `/deploy`, and the AI sets up your GitHub settings for the server you chose, checks everything before the release, confirms the live site responds, and tags each release with the date.

## Engineering Flows

An Engineering Flow is how you and the AI share the work. You pick one in the interview, and each has a short guide.

- **`mattpocock`** (default) — You start each step yourself. The AI asks you questions until the idea is clear, then builds and checks it. Best when you want to stay in control or the idea is still fuzzy ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md)).
- **`superpowers`** — You agree on a plan, then the AI carries it out on its own, handing pieces to fresh helper sessions. Best for bigger work with many parts ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md)).
- **`addyosmani`** — The AI writes a short spec for you to confirm, then builds in small steps with security, speed, and launch checks built in. Best for apps that real users will rely on ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md)).

## Keeping skills up to date

Every file in your project is yours to change from day one. When a new dev-ready version comes out, first update the `dev-ready` skill itself, because it decides which dev-ready version runs:

```bash
npx skills update dev-ready
```

If you installed it as a plugin, update the plugin in your AI tool instead, for example with `/plugin marketplace update dev-ready` in Claude Code.

Then, inside your project, ask the AI to update the project's skills with dev-ready. It refreshes the skills you never changed, shows you the differences before touching any skill you edited, and never touches your app's code, `.env`, or `## Project context`.

## Requirements

- [uv](https://docs.astral.sh/uv/) to create the project. It fetches Python 3.12+ for you when needed. You also need an internet connection to `github.com` while the project is created.
- Docker to run the app.
- `git` to save versions, update skills, and use `/deploy`; `/deploy` also needs GitHub's `gh` tool.
- Works on macOS, Linux, and Windows (inside WSL).

## Advanced: use the CLI directly

If you already know exactly what you want, you can skip the interview and run dev-ready yourself:

```bash
uvx dev-ready init my-app
```

See [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md) for every option (`--dir`, `--flow`, `--with`) and what each exit code means.

## Contributing and license

See [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md) for repository development rules and commands, and report issues at [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues).

MIT — see [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) and [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md).
