# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

繁體中文導覽：<https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md>

dev-ready is an Agent Skill backed by a small non-interactive CLI that scaffolds AI-development-ready FastAPI + React projects. Install the skill into your coding agent first:

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

Ask your agent (in your own language) to create a project. The skill interviews you, runs a version-pinned `uvx dev-ready` command, writes `## Project context` into `AGENTS.md`, sets up the initial superuser and chosen flow before first start, and offers an initial Git commit. You can also run the CLI directly:

```bash
uvx dev-ready init my-app
```

## What a generated project receives

| Layer | Contents |
|---|---|
| Base | Every generated project is FastAPI, React, PostgreSQL, and Docker Compose at a pinned commit of [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) (React built into and served by FastAPI on `:8000`, Mailpit for local email). |
| Agent rules & skills | `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`), canonical skills under `.agents/skills/`, and one committed relative symlink `.claude/skills -> ../.agents/skills` so Antigravity and Claude Code read the exact same files. |
| Engineering Flow | Selected with `--flow`: `mattpocock` (default), `superpowers`, or `addyosmani`, plus `docs/architecture.md` and `docs/requirements.md` skeletons. |
| Optional `--with` items | `security-audit`, `react-doctor`, `webapp-testing`, `frontend-design`, and `design-*` Design References. Off by default. |
| Ownership & updates | `.dev-ready.json` (v6 provenance record). Every generated file is yours to edit; ask your agent to run the skill's update mode to refresh `.agents/skills/` later. |

## Engineering Flows

**Matt Pocock's skills** (`mattpocock`) — A user-driven Engineering Flow whose steps stay in one working session.

- Choose this flow when you want to start each `chain` entry yourself.
- Choose it when the work's shape needs `grill-with-docs`, `grilling`, or `domain-modeling` before specification.
- Choose it when one session should carry the work through `to-spec`, `to-tickets`, and `implement`.

**Superpowers** (`superpowers`) — A model-driven Engineering Flow whose implementation can fan out across fresh subagents.

- Choose this flow when its model-driven `invocation` should start each chain entry after setup.
- Choose it when implementation should fan out through `subagent-driven-development` or `executing-plans`.
- Choose it when `verification-before-completion` should run before work is declared complete.

**Addy Osmani's Agent Skills** (`addyosmani`) — A model-driven Engineering Flow spanning specification, implementation, production readiness, and shipping.

- Choose this flow when `spec-driven-development` should produce a written spec before any code exists.
- Choose it when the work runs to production and wants `security-and-hardening`, `performance-optimization`, and `observability-and-instrumentation` beside the build steps.
- Choose it when its `chain` should end at `shipping-and-launch` rather than at a finished branch.

## Requirements

Python 3.12+ (`uv` recommended) and network access to `github.com` during generation (`git` is not required to generate). Docker is needed to run the stack. Supported on macOS, Linux, and Windows via WSL.

## Development & Links

```bash
uv sync --dev && uv run pytest && uv run ruff check .
```

Skill source: [skills/dev-ready/SKILL.md](https://github.com/MoofonLi/dev-ready/blob/main/skills/dev-ready/SKILL.md) · CLI contract: [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md) · Roadmap: [docs/roadmap.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/roadmap.md) · Issues: <https://github.com/MoofonLi/dev-ready/issues>

MIT — see [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) and [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md).
