# <picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/logo-dark.png"><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/logo.png" height="36" alt="dev-ready"></picture>

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml) [![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/) [![Downloads](https://img.shields.io/pypi/dm/dev-ready)](https://pypistats.org/packages/dev-ready) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

Tell your coding agent what you want to build. dev-ready gives you a running FastAPI + React app, already set up for building with AI.

<p><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/flow.png" width="760" alt="How dev-ready works: Prompt (flow + tools) to App (FastAPI + React) to Build (features + map) and Check (guard + /verify), repeating per feature, then Ship (CI + /deploy)"></p>

dev-ready is a solid starting point, not a design tool. It combines good work by others, the [FastAPI full-stack template](https://github.com/fastapi/full-stack-fastapi-template), established AI workflows, and the frameworks' own skills, and adds what a growing project needs: a guard against destructive commands, checks before the AI says "done", and a guided launch.

**What it costs:** building with dev-ready uses more AI: in our small tests, about two to four times as much at list prices. Much of it goes into planning, testing, and checking. In return you get the foundation: 6 and 7 of the 8 things we look for in a project that will grow (such as database migrations), against 2 and 4 without it. Don't expect a better-looking or better-working first version: two new sites worked equally well with and without it, a third worked worse with it, and looks went both ways. Later changes to a finished site went about equally well too. For a small site you won't develop further, you may not need it. These were single tries judged by AIs: [every test and its limits](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/README.md).

## Quick start

1. Install the `dev-ready` skill. Use one method per tool; installing both gives you two copies.

**Claude Code** (or the **Code** tab in Claude Desktop)

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

Already inside Claude Code? `/plugin marketplace add MoofonLi/dev-ready` and `/plugin install dev-ready@dev-ready` work too.

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

Then install `dev-ready` from the new marketplace.

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**Any other agent** (in a terminal; needs [Node.js](https://nodejs.org/) for `npx`)

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. Open your AI tool and say what you want, in any language. In Claude Desktop, use the **Code** tab: regular chats and Cowork run in a sandbox that can't reach your computer.

> "Use dev-ready to build a client billing portal for small studios."

3. Say yes when the AI offers to start the app: it opens `http://localhost:8000` in your browser. Later, just ask the AI to start the app.

## What the skill does for you

- Talks to you in the language you pick, and checks your computer for `uv`, Docker, `git`, and Python before it changes anything. With your OK, it installs what's missing or opens Docker for you.
- Asks eight short questions, one at a time, each with a suggested answer: what you're building (and whether it handles logins, payments, or personal data), where the folder goes, how much you want to steer (it suggests a flow that fits what you're building), which AI coding tools you have, how it should look, which extras to add, and where it will go live. Then it shows you the command and waits for your OK.
- Builds the project from a tested, pinned template and saves your choices in `AGENTS.md`, so the AI remembers them next time. Passwords and keys never go there.
- Sets up your first admin account, finishes setting up your flow, and offers to save a first version with Git. Then it starts the app and tells you plainly that what you see is still the starting template.
- Shows you a map of your project: your flow's steps in order, and every skill grouped by what you type, what the AI uses on its own, and what is always on (type `/guide` to see it again, with where your work stands). It links your flow's guide in your language and reminds you to type `/deploy` when you're ready to go live. In Claude Desktop on a Mac, it can open your next session in the project folder with the first message already typed.

## What you get

<p><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/install.gif" width="360" alt="Installing the plugin and creating a project"> <img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/guard.gif" width="360" alt="The guard asks before the AI deletes the database"></p>

- **A working app**: Every generated project is FastAPI, React, PostgreSQL, and Docker Compose at a pinned commit of [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template). It runs at `http://localhost:8000`, and Mailpit catches the app's emails while you test.
- **Start and find your way**: ask the AI to start the app (if another project already uses its ports, the AI tells you which one and asks before pausing it; its data stays), and type `/guide` to see what your project has, where your work stands, and the next step. Each feature also has one short page in `docs/features/`: where it opens and when it works. A new conversation starts from there instead of searching the code, and `/verify` checks every feature a change can affect.
- **Works with any AI coding tool**: Claude, Codex, and Antigravity share the same instructions (`AGENTS.md`) and skills (`.agents/skills/`, also linked as `.claude/skills`). Every project also ships the official skills of FastAPI, SQLModel, shadcn/ui, and TanStack Router (with TanStack Query), so the AI follows each framework's own current guidance instead of guessing from memory.
- **Guard rails**: `.agents/hooks/guard.py` stops common AI mistakes: hand-editing generated code; wiping your database with `docker compose down -v` or throwing work away with Git commands like `git push --force` and `git reset --hard` (Claude and Antigravity ask you first; Codex refuses); quick fixes that hide a problem instead of solving it, such as swallowing every error, switching a test off, `@ts-ignore`, or a new `useEffect` in a page; and finishing without checking the files it changed, even when you run everything in Docker. Add your own rules to `.agents/hooks/project-rules.json` whenever you catch the AI repeating a mistake. It is a safety net, not a lock: [see what it catches and misses](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/guard/results.md).
- **Order that lasts**: each new feature gets its own folder, so the fiftieth is as easy to find and change as the first. The guard stops new code that goes into the wrong place, reaches into another feature's inner files, or makes an already long file longer, and comments that only repeat the code or excuse a quick fix. The same rules, plus code style and type checks, also run on GitHub for every pull request and every push to the main branch. GitHub then shows a red cross; it stops a merge only if you turn on branch protection.
- **Proof before "done"**: before the AI says a change is finished, it runs `/verify`: it checks the running app, clicks through the changed screens in a real browser and saves screenshots, runs the tests, looks for passwords and keys left in the code, and tells you exactly what passed, what failed, and what it had to skip. For a repair, it shows you a test that failed before and passes now, or says that it isn't proven. The browser runs inside Docker, so there is nothing extra to install. Type `/verify` yourself any time.
- **A second pair of eyes**: one AI builds and another checks. If you have two AI coding tools, open the other one when a piece of work is finished and type `/second-review`: it tells you in plain words what could go wrong in your app and changes nothing. With one tool, a fresh helper checks the fixes made after the code review.
- **A way to work with the AI**: one of four Engineering Flows (below), starter docs for what you're building (`docs/requirements.md`) and how (`docs/architecture.md`), and a table in your project's `README.md` showing which skill to use when.
- **Optional extras**: security checks, automatic screen checks, a leftover-code finder, structural code rules, checks on every commit, shorter or easier-to-skim answers, a code map, tasteful animations, and a polished look or one modelled on a well-known product (design skills included). The interview suggests the ones that fit.
- **One-command launch**: type `/deploy`, and the AI sets up GitHub for your server, runs checks (including a scan of your history for leaked keys), confirms the live site responds, and tags each release with the date.

## Engineering Flows

A flow is how you and the AI split the work. You pick one in the interview.

- **`mattpocock`** (default) — You start each step. The AI asks questions until the idea is clear, then builds and checks it, in one session or as parallel tasks. Good when you want control or the idea is still fuzzy ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md)).
- **`superpowers`** — You agree on a plan, then the AI runs it on its own, and can hand pieces to fresh helper sessions. Good for big jobs with many parts ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md)).
- **`addyosmani`** — The AI writes a short spec for you to approve, then builds in small steps with security, speed, and launch checks. Good for apps real users depend on ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md)).
- **`pstack`** — Lauren Tan's full set. You type one command per task; the AI picks the matching checklist, keeps the change simple, and shows that it works. Good when you know what you want; it does the most in Cursor ([Flow Guide](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.md)).

## Keeping skills up to date

Every file in your project is yours to change. When a new dev-ready comes out, update the `dev-ready` skill first, since it sets which dev-ready version runs:

```bash
npx skills update dev-ready
```

Installed it as a plugin? Update the plugin in your AI tool instead, e.g. `/plugin marketplace update dev-ready` in Claude Code.

Then, in your project, ask the AI to update the project's skills with dev-ready. Skills you never touched get replaced; for ones you edited, it shows you the changes first. It never touches your app's code, `.env`, `## Project context`, or your own rules in `.agents/hooks/project-rules.json`.

## Requirements

- [uv](https://docs.astral.sh/uv/) to create the project (it installs Python 3.12+ if needed), plus access to `github.com`.
- Docker to run the app. It also runs the AI's browser and the secret scan, so you install nothing else for them.
- Python 3 (`python3`) for the project's start script, `/verify`, and `/guide`; on a Mac it comes with Apple's Command Line Tools.
- `git` for saving versions, updating skills, and `/deploy`; `/deploy` also needs GitHub's `gh` tool.
- macOS, Linux, or Windows (inside WSL).

## Advanced: use the CLI directly

Know exactly what you want? Skip the interview:

```bash
uvx dev-ready init my-app
```

Options (`--dir`, `--flow`, `--with`) and exit codes are in [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md).

## Contributing and license

Development rules and commands are in [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md). Report issues at [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues). MIT — see [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) and [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md).
