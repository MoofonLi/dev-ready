# Changelog

All notable changes to dev-ready are documented here.

## [1.10.0] — 2026-12-30

### Added

- **A fourth way to work: Lauren Tan's pstack.** Choose it in the interview or with `--flow pstack`. You type `/poteto-mode` with your task, and the AI picks the matching checklist, keeps the change simple, and shows that it works. The project gets the complete set, 60 skills, at one fixed version. It does the most in Cursor; in other tools the AI adapts the steps and tells you what it skipped. Choosing it gives the AI no extra permission: it still asks before it publishes, sends your code to another company, starts paid work, or changes settings outside the project.

### Changed

- **The interview no longer offers the same help twice.** It first says what your chosen flow already covers. With pstack, it leaves out the two reply helpers, because pstack has its own, and explains what the other helpers add. You still get any helper you ask for. Nothing changes for the other three flows, and `mattpocock` stays the default.

### Fixed

- **`/guide` no longer mistakes another app on port 8000 for yours.** When another Docker project or program answers on port 8000, `/guide` checks which project owns it and reports that yours is not running.

## [1.9.0] — 2026-12-30

### Added

- **A page for every feature.** New projects keep one short page per feature in `docs/features/`: where it opens and when it works. An AI that starts a new conversation sees what the app can do without searching the code, and `/verify` checks the features your change can affect, not only the page it worked on. `/guide` shows you the list. `/verify` and GitHub say so when a feature has no page or a page points at something that is gone.
- **Errors can no longer be hidden quietly.** The guard stops new code that swallows every error without doing anything, and tests that are switched off to make the result green. The AI has to find the cause, or write down a reason from outside the code.
- **A repair needs proof.** When something is broken, the AI first writes a test that fails because of the fault, then repairs it, and shows you that the same test passes. Without that, it has to say "not proven" or "workaround".

### Changed

- **`AGENTS.md` is about a third shorter.** An AI reads it in every conversation. What a check already explains when it stops the AI is no longer explained there as well. Warnings about losing data or opening access stay.
- **Updating an existing project** asks about the pages and about hidden errors separately. It writes pages from your own app, never replaces a page you have, and changes no application code.

### Fixed

- **The guard named the wrong command for the list of pages.** When it stopped an AI from editing that generated file, it pointed to the command for the API client, which does not refresh the list.

## [1.8.0] — 2026-12-29

### Added

- **A folder for every feature.** In new projects, each new feature gets its own folder for its tables, rules, and pages. The guard stops new code that goes into the shared files instead, that reaches into another feature's inner files, or that makes a file of more than 400 lines longer. The template's own users and items stay where they are.
- **The same rules on GitHub.** Until now, the guard only looked at work that was not saved in Git yet, and only on your computer. Now `/verify` also checks what you committed but did not push, and GitHub checks every pull request and every push to the main branch: the guard's rules, code style, and types. GitHub shows a red cross; it stops a merge only when you turn on branch protection. `/deploy` tells you when the latest result is red or missing.
- **Comments need a reason.** The guard stops new comments that only repeat the code, switch code off, or excuse a quick fix, because the next AI copies them. A comment that starts with `why:` and gives a reason from outside the code, or one with a link, is fine.

### Changed

- **Updating an existing project** offers the GitHub checks and the comment rule in one question. It never switches on the rules for folders and file length, and never moves your code.
- **You can switch the new rules off** in `.agents/hooks/project-rules.json`, under `built_in`.

## [1.7.5] — 2026-12-29

### Changed

- **Superpowers is now version 7.1.0.** When it shows you the plan, it also asks how to build: "Native", where the AI does every step itself (cheapest and fastest), or "Subagent-driven", where fresh helpers build and check the steps (most thorough). It notes finished steps, so a new conversation can go on from there. The Flow Guide says which one fits.
- **Newer versions of the other bundled skills**: Matt Pocock's and Addy Osmani's flows, `frontend-design`, `i-have-adhd`, SQLModel, and TanStack Router. Addy Osmani's flow now stops after writing the spec until you confirm it.
- **The README says what dev-ready is for and what it costs**: a solid base for a project that will grow, not a design tool, for about two to four times as much AI in our small tests.
- **New projects start from a newer base template**, which fixes a cause of occasional "502" errors on the live site.

### Fixed

- **Superpowers is told to leave files it did not make.** In new projects, a rule tells the AI to keep unknown files in its scratch folder and name them, instead of deleting them with the rest. It is an instruction, not a lock.
- **`/guide` finds all specs of Addy Osmani's flow**, also the ones in the `spec/` folder.
- **Addy Osmani's flow no longer sends the AI to a command your project does not have.**

## [1.7.4] — 2026-12-26

### Fixed

- **The new project's `README.md` no longer shows a wrong password** when you picked your own before the first start.

## [1.7.3] — 2026-12-25

### Added

- **A Test Site, so tests no longer leave accounts, bookings, or orders in your app.** Browser tests, and any trial clicking that creates or changes something, now run on a temporary second copy of your app with an empty database and a mailbox of its own. Only your own computer can open it. After browser tests it is always removed, also when a test fails or the run is stopped. After trial clicking, the AI removes it when it is done, and if that was forgotten, the next run does. When the AI cannot be certain that your data stays out of reach, it says so and starts nothing. The AI only looks at your own site.
- **The AI looks for a fault in your real database first.** When something is broken, it checks the real database, and then repeats the problem on the Test Site by entering the same case. Passing tests no longer count as proof that your database is fine.

### Changed

- **Small changes are checked faster.** The AI can run only the checks or the single test a change needs, and says which ones it left out. The first check of a feature and every deployment still check everything.
- **`/verify` tests your current backend, and only your own app.** Backend tests always use your current files and a throwaway database. When the running backend is older than your files, `/verify` says so and asks for a restart. It does not compare the pages, so rebuild the app after changing them. It only asks your own app whether it is healthy, never another project that happens to use the usual port.
- **Your tests on GitHub now start for `main` as well as `master`** in new projects. Before, a new project's tests did not run after a push. Nothing is deployed by this.
- **Existing projects get the Test Site and the new `/verify`** the next time you ask dev-ready to update them. The other changes to the app itself reach new projects only.

### Fixed

- **Your password no longer ends up in Git.** In new projects, Git ignores `.env`, the file with your passwords. `.env.example` holds only the defaults, and starting a fresh copy of the project creates `.env` from it. In an existing project, ask dev-ready to update it: it tells you when your passwords are in Git and offers to fix it. Then change the password too, because the old one stays in the history.
- **A door meant only for tests is closed.** The base template let anyone who could reach your local app create accounts through a test-only address, without the normal sign-up. In new projects it is closed, and only tests open it. The normal sign-up page works as before.
- **New projects no longer start with a failing check on GitHub.** The commit-checks workflow is only included when you chose commit checks, and the browser tests now also run on pull requests in private projects.
- **The project's own guides no longer tell you to run tests that empty your app's database.**
- **Starting the app no longer shows your password** when there is a typing mistake in `.env`.
- **`/verify` now checks the frontend's code style without Bun on your computer.** Before, it passed that check without running it.
- **`/verify` no longer fails on files the browser tests leave behind,** and no longer calls a lost database connection a difference in the database. Renaming or deleting a backend test no longer needs a restart.

## [1.7.2] — 2026-12-24

### Changed

- **The guard catches more ways to lose your data or code.** It now also stops the AI before it empties or deletes database tables, takes the database back to its empty first state, sends such commands to the database another way, deletes your main source folders (with `rm` or a broad `find`), or removes the Git records that can bring lost work back. Claude and Antigravity ask you first; Codex refuses. It is still a safety net, not a lock: [see what it catches and misses](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/guard/results.md). Cleaning caches, deleting one feature's folder, and stepping the database back once still work without a question.
- **Existing projects get the new guard** the next time you ask dev-ready to update them. If you edited the guard yourself, you are asked first.

### Fixed

- **The guard follows a plain `cd`**, so changing folder first no longer hides the commands it knows, and deleting a folder of the same name outside your project no longer raises a false alarm.

## [1.7.1] — 2026-12-24

### Changed

- **The guard catches more dangerous commands.** It now also stops the AI before it deletes Docker volumes, drops a database, removes your project, `.git`, `backend`, or `frontend` folder, force-switches branches, discards a whole folder of changes, clears stashed work, or deletes a branch by force or on GitHub. Claude and Antigravity ask you first; Codex refuses. Undoing a single file still works without a question.
- **The guard blocks two more quick fixes** in frontend code: `as any`, and `@ts-expect-error` without a reason.
- **Existing projects get the new guard** the next time you ask dev-ready to update them. If you edited the guard yourself, you are asked first.

### Fixed

- **Dangerous commands no longer slip past the guard** when they are split over several lines or wrapped in brackets or an `if`, and generated files are now protected from shell commands such as `cp`, `mv`, `sed -i`, and `rm`.
- **No more false alarms on quoted text.** A commit message that contains `;`, `&&`, or the name of a dangerous command now passes.
- **Two projects on one computer no longer overwrite each other's Docker image.** New projects put their own name in front of the backend image and the Traefik router and service names. Existing projects keep their current Docker files.
- **The progress line stays on one line** in narrow terminals instead of repeating down the screen.

## [1.7.0] — 2026-12-23

### Added

- **A second AI can check the work.** Every project now has `/second-review`. If you use two AI coding tools, one builds and you type `/second-review` in the other when a piece of work is finished: it tells you in plain words what could go wrong in your app, and changes nothing. With one tool, a fresh helper checks the fixes made after the code review. `/guide` tells you when a review is waiting.
- **The interview asks which AI coding tools you have**, so it can set up who builds and who checks. "Just this one" is a fine answer.
- **Choose how much your app moves.** The look question now also settles calm, some movement, or lively. For the last two, the new `motion-ui` extra teaches the AI to add tasteful animations from three checked sources (Motion Primitives, Cult UI, and React Bits), keep them off forms and checkout, and respect visitors who turn animations off.

### Changed

- **The guard allows `useEffect` in one more place**: installed animated components in `frontend/src/components/motion/`. Everything else there is still checked.
- **IBM Bob is no longer mentioned** in the READMEs, the interview, or `/guide`. Projects still work in it.

## [1.6.0] — 2026-12-17

### Removed

- **`webapp-testing`.** Checking the app in a real browser is now built into every project (see the Browser Tool below), so `--with webapp-testing` is no longer accepted. Updating an older project tells you it was dropped.

### Added

- **Ask the AI to start your app.** Every new project ships a start script (`.agents/start/start_app.py`) that the AI runs when you ask it to start the app. It opens Docker Desktop on a Mac if needed, reads which ports the app uses, and tells you by name when another project or program already holds one. It stops another dev-ready project only after you agree, and never deletes its data. Then it prepares the database, starts everything, checks that `http://localhost:8000` answers, and opens it in your browser.
- **`/guide` shows where you are.** Type `/guide` any time to see your flow's steps in order, every skill grouped by what you type, what the AI uses on its own, and what is always on, plus where your work stands and the single next step, in your language.
- **The AI can use a real browser with only Docker.** Every project is set up with Microsoft's Playwright browser tool, run from a pinned Docker image, for Claude, Codex, Antigravity, and IBM Bob. The AI clicks through your app and saves screenshots for `/verify` without Node.js or Chrome on your computer.
- **Leaked passwords and keys are caught.** `/verify` scans your code for secrets with gitleaks (from a pinned Docker image), and `/deploy` scans your Git history before anything is pushed. Findings are shown with the value hidden. Add a wrongly flagged value to `.gitleaksignore` to accept it.
- **Three new extras.** A leftover-code finder (`knip`, now recommended by default) that spots unused files and packages; structural code rules (`ast-grep`) that turn a repeated code-shape mistake into a rule; and checks on every commit (`prek`), which runs lint and the secret scan before each commit. `/verify` runs the first two when you choose them.
- **`/wait-what`** (`mattpocock` flow) asks the AI to explain its last message again, more simply.

### Changed

- **Setup checks your computer first.** dev-ready now runs a quick check for `uv`, Docker, `git`, and Python before the interview. With your OK, it installs what is missing, opens Docker Desktop when it is closed, or walks you through installing Docker.
- **The flow suggestion matches what you are building.** A fuzzy idea or first project gets Matt Pocock's skills; an app for real customers, payments, or an upcoming launch gets Addy Osmani's; large work the AI should drive gets Superpowers.
- **Setup ends with your app running.** dev-ready offers to start the app, tells you plainly that what you see is still the starting template, and shows the `/guide` map. In Claude Desktop on a Mac, it can open your next session in the project folder with the first message already typed.
- **The FastAPI template is updated** to its latest commit.

## [1.5.0] — 2026-12-16

### Added

- **Official framework skills in every project.** Every new project ships the official skills of the frameworks it is built on: `fastapi`, `sqlmodel`, `shadcn`, and TanStack Router's `router-core`, `react-router`, and `router-query`, so the AI follows each framework's own current guidance instead of guessing from memory. They come with every flow, need no extra question in the interview, and arrive in existing projects the next time you update. Only the React parts of TanStack Router are included, so the AI is never pointed at Vue, Solid, or server-rendering APIs this project does not use.
- **`/implement-spec` builds a planned feature in parallel** (`mattpocock` flow). After `/to-spec` and `/to-tickets`, type `/implement-spec` once: the AI builds the tickets that do not depend on each other at the same time, each in its own copy of the code, and joins them on one branch. `/implement` still builds one ticket at a time. Both end with `/verify`, and design guidance from `frontend-design` and brand Design References reaches both.
- **`/handoff` and `/wizard`** (`mattpocock` flow). `/handoff` writes a short note, outside your project and without secrets, so a fresh session or another coding tool can pick up the work. `/wizard` writes a step-by-step script that walks you through manual setup in outside dashboards, such as API keys, sign-in apps, or domain names, and saves the values to `.env` or GitHub secrets.

### Changed

- **The `mattpocock` skills are updated to their latest version.** The glossary they keep is now called `GLOSSARY.md` instead of `CONTEXT.md`. When you update an older project that already has a `CONTEXT.md` glossary, the AI suggests `/setup-matt-pocock-skills`, which offers to rename it for you.

## [1.4.0] — 2026-12-15

### Added

- **Proof before "done": the built-in `/verify` skill.** Every new project ships `.agents/skills/verify/`. Before the AI says user-visible, API, database, or bug-fix work is finished, it checks the running app at `http://localhost:8000`, looks at the changed screens in a real browser and saves screenshots to `.scratch/evidence/` (kept out of git), and runs `scripts/verify_app.py`, which reports each check as PASS, FAIL, or SKIP: the guard checks, the live app and Mailpit, the database migrations (one Alembic head and a clean `alembic check`), backend lint and tests, frontend type checks and build, and the screenshots themselves. Backend tests run in a separate `app_test` database, because the template's test suite deletes every user and item in the database it uses. You can type `/verify` yourself any time.
- **Your own guard rules.** `.agents/hooks/project-rules.json` lets you add red lines of your own (which files, what is forbidden, and what to say). The AI checks them on every edit, at the end of every turn, and in `/verify`, and dev-ready updates never overwrite the file. When you correct the same mistake twice, ask the AI to turn it into a rule or a test (the Guardrail Ratchet).
- **The guard asks before destructive Git commands.** `git push --force`, `git reset --hard`, `git clean -f`, and discarding every change with `git checkout -- .` or `git restore .` now need your explicit OK in Claude, Codex, Antigravity, and IBM Bob. Ordinary commands such as `git push`, `git checkout -b`, and `git restore --staged .` pass as before.
- **The guard blocks quick fixes that hide problems.** New `useEffect` calls in React pages and components, and comments that silence the type or lint checkers (`@ts-ignore`, `@ts-nocheck`, `biome-ignore`, bare `# type: ignore` or `# ruff: noqa`, `# mypy: ignore-errors`), are blocked when the AI writes them. Only new lines are judged, so the template's own code is never flagged.

### Changed

- **Turn-end lint checks now work when you run everything in Docker.** If `ruff` is not installed on your computer, the guard checks the changed backend files inside the already-running `backend` container. It never starts a container or installs anything.
- **Real-browser testing is built in, not an extra.** The interview no longer recommends `webapp-testing`, whose scripts expected a separate dev server on port `5173`. It stays available with `--with webapp-testing`, so existing projects keep updating cleanly.
- **`AGENTS.md` stays short.** Instead of collecting more and more prose rules, it now tells the AI to turn repeated corrections into tests or guard rules, keep project facts in `## Project context`, and package repeatable procedures as skills.
- **Updating a project brings in `/verify` and the new guard script,** and never touches `.agents/hooks/project-rules.json`.
- **The `react-doctor` skill runs `bun run doctor`** to match the project's Bun toolchain.

## [1.3.2] — 2026-12-14

### Fixed

- **dev-ready tells you up front when it cannot reach your computer.** In Claude Desktop's regular chat or Cowork, the agent runs in a sandbox that cannot use your terminal. The skill now notices this right after the language question and asks you to open Claude Desktop's **Code** tab (or Claude Code in a terminal or editor) instead of asking you to run checks for it.
- **No more stray test files.** Checking whether your project folder is writable no longer leaves hidden test files on your Desktop.

### Changed

- **The README says where to use dev-ready in Claude Desktop:** the **Code** tab, which runs on your computer.

## [1.3.1] — 2026-12-14

### Fixed

- **The interview stays in plain language, even in choice pickers.** When your agent shows a pick-from-a-list question, its options now use everyday words in your language instead of skill ids or vendor names, each picker holds one question, and open questions such as "what are you building?" are asked in plain text instead of being skipped to fit a picker.
- **"What are you building?" is always asked.** Saying "create a new project" no longer counts as answering it.
- **Every optional helper is explained.** The helper recommendation now gives each recommended helper one line on what it does for you, and lists every other available helper the same way so you can add any of them. The look question names example products (such as Stripe, Notion, and Apple) and lists more on request.

### Changed

- **Clearer plugin install steps.** The README spells out where to click in Claude Desktop (Customize → Plugins → Add → Add marketplace → Add from a repository) and adds the terminal form `claude plugin marketplace add MoofonLi/dev-ready` for places where `/plugin` is unavailable, such as the VS Code extension.

## [1.3.0] — 2026-12-05

### Added

- **Install dev-ready as a plugin.** Besides `npx skills add MoofonLi/dev-ready --skill dev-ready`, you can now install `dev-ready` straight from this GitHub repository as a plugin in Claude Desktop and Claude Code (`/plugin marketplace add MoofonLi/dev-ready`), Codex (`codex plugin marketplace add MoofonLi/dev-ready`), Antigravity (`agy plugin install https://github.com/MoofonLi/dev-ready`), and IBM Bob. All four install the same skill, and the README explains how to update each way.
- **Generated projects work in Claude, Codex, Antigravity, and IBM Bob.** A committed `.bob/skills -> ../.agents/skills` link joins `.claude/skills`, so every agent reads the same `AGENTS.md` and skills.
- **Agent Guard Hooks.** Every new project ships one small Python script, `.agents/hooks/guard.py`, wired into all four agents. It stops the agent from hand-editing the generated frontend API client (and tells it to run `bash scripts/generate-client.sh`), stops `docker compose down -v` from wiping your database without your explicit consent (Claude and Antigravity ask you; Codex and IBM Bob block it), and, before Claude, Codex, or Antigravity finishes a turn, runs quick `ruff` and `biome` checks on the files changed during that turn so it fixes its own mistakes first. Your own uncommitted work is left alone. The checks skip themselves when those tools are not installed, for example when you run everything in Docker. Codex asks you once, via `/hooks`, to trust the project's hooks.

### Changed

- **Picking a brand's look now brings the craft to apply it.** Any `design-*` Design Reference (for example `design-ibm`) automatically installs `frontend-design` too, including when you pass `--with design-ibm` to the CLI directly, and the build step tells the agent to apply that craft using the brand's design guide.
- **A shorter interview: seven questions instead of ten.** Logins, payments, and personal data are asked as part of "what are you building?", and the optional helpers (screen health checks, real-browser testing, the two reply skills, and a security check when your app handles sensitive data) are proposed together in one message tailored to your app, which a single "yes" confirms. You can add the code map or drop anything in the same reply.
- **Upstream's unused `.pre-commit-config.yaml` is no longer copied into new projects.** It needed extra tooling, called `npm` instead of `bun`, and referenced a script dev-ready already removes.

## [1.2.0] — 2026-12-02

### Changed

- **The `dev-ready` skill talks to you in plain language, in the language you choose.** Its first question is which language to use (English, 繁體中文, 简体中文, Français, or another), and every later message stays in that language, including technical explanations and errors. The interview asks one question at a time, gives a recommended answer each time, explains each choice by what it means for your app, and keeps skill names and flags out of the conversation until the final command you approve.
- **Your project lands in the folder you name.** The skill recommends an English folder name, because Docker cannot build the app from a folder path in other scripts, and warns you once if you keep a name such as `測試devReady`. It derives the internal English project name and tells you what it chose, and checks that it can write to that folder before generating. If it cannot reach the folder, as can happen in a sandboxed desktop session, it stops and explains how to give it access instead of generating somewhere else.
- **Choosing a flow is a plain comparison.** Each Engineering Flow is described by who decides the next step, what it suits best, and where its work ends, with Matt Pocock's flow recommended when you are unsure. The Flow Guide introductions in all four languages are rewritten the same way.

### Added

- **The hand-off teaches your flow.** After generation, the skill explains in a few sentences how to start with the flow you chose and links its Flow Guide in your language.
- **`prototype` in the `mattpocock` flow and `idea-refine` in the `addyosmani` flow.** `/wayfinder` can now send prototype tickets to `/prototype`, and `/interview-me` can hand off to `/idea-refine`. Existing projects pick them up through the skill's update mode.
- **`caveman` and `i-have-adhd` return as optional skills.** `/caveman` makes the agent answer briefly, which helps while implementing; `/i-have-adhd` makes answers structured and easy to skim, which helps while learning or thinking a problem through. They do not conflict: install both and switch each on when the moment calls for it, and say "normal mode" to stop.
- **`graphify`, an optional local code map.** The agent keeps a map of your code so it finds things faster as the project grows. It needs one small extra program, `graphifyy`, which the skill installs at a pinned version only with your consent.

## [1.1.0] — 2026-12-02

### Changed

- **Four-language user-journey README.** `README.md` is rewritten around the skill-first user journey with full paragraph-for-paragraph translations in French (`README.fr.md`), Simplified Chinese (`README.zh-CN.md`), and Traditional Chinese (`README.zh-TW.md`), an inline language switcher, and absolute links that work directly on PyPI (`README-pypi.md` is retired).

### Added

- **Built-in `/deploy` skill in every generated project.** Every scaffolded project now includes a user-invoked `deploy` skill under `.agents/skills/deploy/`. On first run it checks `gh` and your GitHub remote, lists the exact GitHub Repository Secrets and Variables your Deployment Route needs (`FastAPI Cloud` via `.github/workflows/deploy.yml` or `Docker Compose on a Linux VM` via `.github/workflows/deploy-docker-compose.yml`), generates cryptographic secrets locally and pipes them directly to `gh secret set` without writing them to files or printing them in chat, and refuses `changethis` placeholders. On every run it checks a clean working tree, backend/frontend tests and lint, pending Alembic migrations, and green CI, watches the deployment, polls `/api/v1/utils/health-check/`, tags live releases by date (`vYYYY.MM.DD` / `vYYYY.MM.DD.N`), and provides tag rollback instructions if a deployment fails. Unsupported platforms (such as Cloud Run, Render, or Vercel) receive an upfront warning — including architecture guidance for Vercel — and proceed only on explicit confirmation.
- **Deployment Route question in the `dev-ready` skill.** During project creation, the skill now asks where you plan to deploy (`FastAPI Cloud`, `Docker Compose on a Linux VM`, another platform, or `undecided`), records the choice in `AGENTS.md` under `## Project context`, offers to align `.github/workflows/deploy.yml`'s push branch when your repository uses `main` instead of `master` (with your consent), and points to `/deploy` in the final hand-off. Existing v1.0 projects pick up `deploy`, `wayfinder`, and `research` automatically through the skill's update mode.
- **Four-language Flow Guides for every Engineering Flow.** `docs/flows/mattpocock/`, `docs/flows/superpowers/`, and `docs/flows/addyosmani/` now ship in English, French, Simplified Chinese, and Traditional Chinese, mapping eight everyday development situations (from a tiny change or multi-session feature to a huge ambiguous goal, a bug, or a deployment) to that flow's skills. Each generated project's `README.md` embeds the English situation table for its selected flow so your agent can route from it directly.
- **`wayfinder` and `research` in the `mattpocock` flow.** Projects using `mattpocock` now include `/wayfinder` and `/research` for charting large or ambiguous goals before writing a spec.

## [1.0.0] — 2026-12-02

### Removed

- **`dev-ready check` and `dev-ready upgrade` commands** (exit codes 6–9, stamp inventory hashing, and automatic pre-1.0 project migration). Removed commands and pre-1.0 flags exit 2 with instructions to reinstall the `dev-ready` skill.
- **Interactive terminal prompts, Category flags (`--categories`, `--dev`, `--security`, `--quality`, `--design`, `--token-optimize`), `--agents`, and `--development-loop`.**
- **Agent Targets, per-skill links, Windows directory junctions, `setup-project` inside generated projects, Token Optimize items (`caveman`, `i-have-adhd`, `code-memory`), and `.mcp.json` generation.**

### Changed

- **Copier-free upstream tarball fetch at `77e550a`.** `dev-ready init` now downloads the pinned `fastapi/full-stack-fastapi-template` archive directly with Python's standard library (`tarfile` `filter="data"`), requiring neither `copier` nor `git` to generate a project. Generated projects match upstream's new topology: React built into and served by FastAPI on `http://localhost:8000`, `docker compose run --rm backend bash scripts/prestart.sh` before `docker compose watch`, Mailpit for local email, and upstream's tracked local-development `.env` with `PROJECT_NAME` set.
- **Non-interactive CLI with a flat `--with` catalog.** `dev-ready init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS] [-y|--yes]` runs without interactive prompts, and `rich` is now the sole runtime dependency. `.dev-ready.json` simplifies to write-only stamp version 6.
- **Platform support narrows to macOS and Linux, with Windows through WSL.**

### Added

- **The `dev-ready` skill now sets up the project it generates and updates skills later.** Installed via `npx skills add MoofonLi/dev-ready --skill dev-ready` (`SKILL.md` plus `references/`), it converses in your language, checks `uv`/Docker/`git`, interviews and runs a version-pinned `uvx dev-ready==X.Y.Z init` command, fills `## Project context` in `AGENTS.md`, offers superuser and flow setup before first start, offers an initial Git commit, and provides a Git-backed update mode that refreshes untouched skills under `.agents/skills/` without touching application code, `.env`, or `## Project context`.
- **One committed `.claude/skills -> ../.agents/skills` symlink in every generated project.** Both Claude Code and `.agents/skills/`-native agents (such as Antigravity) discover the exact same skill files out of the box after cloning.
- **`AGENTS.md` gains `## Changing configuration`, a configuration-sync rule, provenance note, and `## Project context`.** Generated `README.md` folds in the selected Engineering Flow's guide and a concise `## Deployment configuration` pointer for SMTP and Sentry.

## [0.13.0] — 2026-08-30

### Added

- **A third development method is selectable, and none is marked "coming soon"
  any more.** Its steps are started by the agent itself, and its chain runs from
  a written specification through planning, incremental implementation,
  test-first work, and review, ending at shipping rather than at a finished
  branch. Twenty steps come with it, so work headed for production can reach
  security hardening, performance, and instrumentation beside the build ones.
  All three offered methods are now available.
- **A new Token Optimize item** that keeps agent answers structured and
  scannable. The Category description widened to match what it now holds:
  reducing context use, keeping output legible, and improving codebase recall.

### Changed

- **`init` accepts a destination that already has content.** Generation used to
  refuse anything but an absent or empty directory. It now writes into an
  occupied one, and **never touches, moves, or removes content that was there
  first**. Exit 4 covers a new case: one or more top-level entries in the
  destination colliding with entries the new project would create. The failure
  state is always a set of whole entries, never a half-written file, and any
  entry that could not be put back is named. An absent or empty destination is
  unchanged — it still finalizes with a single atomic rename.
- **Choosing a development method now shows criteria, not just a description.**
  Each method carries the situations it suits, and the one-line description
  became a short menu label. Both existing methods' descriptions are rewritten a
  second time in two versions as a result.
- **The pre-generation confirmation, the method comparison, and the generation
  report are coloured.** v0.11 ruled the report plain text; that ruling is
  superseded. These three screens are the only coloured surfaces — prompts,
  progress, `check`, `upgrade`, and errors are unchanged. Colour is dropped
  whenever `NO_COLOR` is set or output is not a terminal, and every screen stays
  fully legible without it.
- **`rich` is a new runtime dependency**, required by those three screens.

### Fixed

- **`check` no longer reports a project's own `.git` directory as a problem.**
  Running `git init` in a generated project and then `check` told you an
  upstream change had leaked template-repository files and to stop using the
  pin. Nothing was wrong. The rule that forbids those paths belongs to
  generation, which still enforces it; `check` and `upgrade` no longer apply it
  to projects you have since put under version control.

### Upgrade from v0.12

Run `dev-ready upgrade PATH` with v0.13. **No new selection input is required**
and the stamp stays at version 5 — the third method and the new Token Optimize
item are available to select, not applied to existing projects.

## [0.12.0] — 2026-08-22

### Breaking changes

- **Agent skill directories are now links, not files, and they are excluded
  from version control.** A cloned project needs one `uvx dev-ready upgrade`
  before its agent sees anything.
- **A filesystem that cannot hold links can no longer receive a project with a
  selected Agent Target**, where v0.11 could. An explicit `--agents none`
  project is unaffected.
- **An existing project with a selected Agent Target on such a filesystem can
  no longer be upgraded.** The attempt exits 9, rolls back completely, and
  leaves the project on v0.11 until it is moved somewhere links work.

### Added

- A second development method is selectable. Its steps are started by the
  agent itself. A project using it keeps its plans under
  `docs/superpowers/plans/` and its design documents under
  `docs/superpowers/specs/`. Executable files arrive executable on macOS and
  Linux; on Windows, execution depends on the shell.

### Changed

- The first method's description is rewritten as a selection criterion. The
  new wording is what the interactive prompt shows.

### Upgrade from v0.11

Run `dev-ready upgrade PATH` with v0.12; no new selection input is required,
and the stamp stays at version 5.

The old pointer files at each selected Agent Target are retired once and
replaced by links. A hand-edited pointer file is preserved and reported; its
link is not created until that directory is empty.

`--dry-run` reports the complete plan without mutation; a failure restores
writes, deletions, and links together; a repeated successful upgrade plans no
further changes. Base Provenance and upstream application content remain
unchanged.

## [0.11.0] — 2026-08-18

### Breaking changes

- **`--flow spec-loop` and `--development-loop spec-loop` now exit 2.** The
  development-loop identifier was renamed to `mattpocock`. The error names the
  new value. `--flow` is the documented spelling; `--development-loop` remains
  a permanently accepted alias. Existing project stamps that record `spec-loop`
  still resolve through the alias and upgrade without editing.
- **A flag answers only its own question.** On v0.10.1, `--security
  security-audit` (and `--agents windsurf`, and `--development-loop
  mattpocock`) selected every catalog item and asked nothing. Those invocations
  now select the Default Set plus the named answer. `--yes` alone and
  `--categories all` are unchanged. A non-TTY `init` given only `--agents` and
  no `--yes` now exits 2.

### Added

- A project’s development method is now chosen and named. Interactive `init`
  asks the Engineering Flow first — even while only one is selectable — and
  lists two coming-soon entries the cursor cannot land on.
- Every optional Category is now shown to every interactive user. Pressing
  Enter through them still produces the lean Default Set, identical to `--yes`.
- A generated project can be configured without reading `.env` by hand.
  `setup-project` is written into every project and is the first next step the
  generation report prints.
- Seventy-four Design References are selectable, as ordinary Design Category
  items. `--design design-stripe,design-linear` still behaves as it did.
- The MIT copyright notice now travels with the copied skills, matching the
  Apache skills that already carried theirs.
- The Generation Skill installs as a Claude Code plugin and a Codex plugin
  from this repository, in addition to the existing
  `npx skills add MoofonLi/dev-ready --skill dev-ready` channel.

### Changed

- Interactive prompts share one style. Announced Flows render as dimmed,
  unselectable rows.
- The generation report is a counted summary rather than a comma-joined wall
  of paths. It stays plain text with no colour.
- A docs-only Design selection collapses to one line in `implement/SKILL.md`.
  The two shipped Design Reference descriptions no longer distinguish
  light-versus-dark. An existing project sees both on upgrade if that file was
  not edited.
- Generated loop guidance is named `## Engineering Flow`, starts at
  `setup-project`, and no longer lists `tdd` and `code-review` as peer steps of
  `implement`.

### Upgrade from v0.10

Run `dev-ready upgrade PATH` with v0.11; no new selection input is required,
and the stamp stays at version 5. The old loop name `spec-loop` resolves to
`mattpocock`.

What arrives as new managed files: the `setup-project` skill (and a Pointer
Stub at each selected Agent Target), the MIT notice files beside the copied
skills, and — when any Design Reference is selected — `docs/design-md-LICENSE.md`.
An untouched `AGENTS.md` is replaced with the Engineering Flow section.

If the project selected the two shipped Design References and nobody edited
`implement/SKILL.md`, that file is replaced too: the mounted block becomes one
docs line, and the two descriptions lose their light-versus-dark wording.

There is no v0.10-style hole. Every new path is a managed file, so `upgrade`
adds it. Edited files stay edited under the ordinary rule. `--dry-run` reports
every planned write and deletion without mutation; a failure restores writes
and deletions together; a repeated successful upgrade plans no further
changes. Base Provenance and upstream application content remain unchanged.

## [0.10.1] — 2026-08-11

### Fixed

- **Interactive `dev-ready init` works again.** In 0.10.0 it could not get past
  its own prompts: the first multi-select raised
  `ValueError: Cannot use j/k keys with prefix filter search`, because
  type-to-filter was enabled without disabling the j/k movement keys that
  questionary refuses to combine with it. Every interactive run hit this — the
  Category prompt, the item prompt, and the Agent Target prompt alike. Arrow
  keys still move the selection; j/k now type into the filter, which is what
  enabling the filter was for. `--yes` and the fully-flagged non-interactive
  paths were never affected.
- **The Category item prompt no longer crashes on an empty list.** Accepting the
  Default Set and adding no Category leaves only `dev`, whose sole item is the
  development loop itself — so the item prompt had nothing to offer and
  questionary raised `AttributeError: 'InquirerControl' object has no attribute
  'pointed_at'`. The prompt is now omitted when the chosen Categories offer no
  item outside the development loop: there is nothing to choose between, and a
  checkbox over an empty list is not a question. This sat directly behind the
  first crash on the default path and would have surfaced the moment it was
  fixed.

No selection, flag, exit code, stamp version, or generated file changed. A
default interactive run produces exactly the Default Set with the `claude` Agent
Target, as before.

## [0.10.0] — 2026-08-09

### Breaking changes

- **An absent `--agents` no longer means every agent.** It used to resolve to
  every declared Agent Target; it now resolves to `claude`, and `--yes` does the
  same. Scripts that relied on the old default must name the targets they want.
- **`--agents all` keeps its meaning, but its meaning grew.** v0.9 declared 2
  Agent Targets, so `--agents all` wrote roughly 24 Pointer Stub files. v0.10
  declares 57, so the same flag now writes roughly 684. To keep v0.9’s output
  exactly, pass `--agents claude,windsurf` instead.
- **`--dev setup-all` now exits 2.** The identifier is retired: the skill it
  named is part of the always-generated development loop, so every project
  receives it and nothing selects it. Remove the flag; a project stamp that
  records the identifier still upgrades without manual editing.

### Added

- Enhancement guidance now appears inside the development-loop step that acts on
  it. Selecting the security audit or the React quality check adds guidance to
  the project’s code-review step, the web-app testing Enhancement adds it to the
  testing step, and the design references add it to the implementation step. A
  project that selects none of them gets loop skills identical to before.
- Every generated project states its own tech stack, the exact commands to test,
  lint, format, and type-check both halves of it, and that its `AGENTS.md` is
  the project’s standards source — including rules no tool can enforce, such as
  which files are generated rather than hand-edited. This is true even for a
  project that selects nothing at all.
- A generated project ignores `.env` and `.env*` from the first commit, so the
  random secrets dev-ready itself writes into `.env` do not land in git history.
- The generation report and the generated `README.md` now name the default
  administrator login and where its password lives, together with the reason it
  is urgent: the backend creates that user only when it is absent, so changing
  the password after the first start changes the file and not the login.
- Far more coding agents can find the generated guidance. dev-ready now declares
  a target for every agent that its pinned reference list gives a project-level
  directory of its own, and a CI job fails when the two diverge. Agents that
  read the standard location were already supported and still need no target;
  they are named in the prompt and in the generation report.
- The deployment workflows are part of a generated project again. They were
  written by upstream for downstream users, and the deployment guide dev-ready
  keeps is about how to use them.

### Changed

- The AI-invokable generation skill is an interview. It asks what you are
  building, maps the answer onto the catalog, and proposes one command with a
  reason for each selection instead of asking you to choose flags.
- Accepting the defaults now leads straight to the Enhancement menu. The
  confirmation step that stood in front of it is gone, and pressing Enter
  through the menus still produces the same lean project as `--yes`.
- Every project receives its `architecture` and `requirements` documentation
  skeletons, whichever Categories are selected. They are part of what dev-ready
  always writes rather than something that can be declined by accident.
- The generated project’s development-loop guidance names its execution step,
  which was generated but never mentioned.
- The generated `BACKEND_CORS_ORIGINS` no longer allows a third party’s
  hostname.

### Removed

- The opt-in setup Enhancement as a selectable item. Its skill is now part of
  the always-generated development loop.
- The confirmation prompt that asked whether to add Enhancements to the defaults.

### Upgrade from v0.9

Run `dev-ready upgrade PATH` with v0.10; no new selection input is required, and
the stamp stays at version 5.

**The `.env` fix does not reach your existing project — this is the one thing to
check.** An untouched `README.md` is replaced, because it has been an
overlay-managed file since v0.2, so the credential disclosure does arrive. Your
root `.gitignore` is a different case: a project generated before v0.10 carries
upstream’s own copy at that path, a file dev-ready never wrote and has no record
of, and dev-ready does not replace a file it did not write. `upgrade` reports it
under `Skipped (user-modified)` and moves on.

**Do this by hand:** add `.env` and `.env*` to the project’s root `.gitignore`.
Adding the pattern does not remove an `.env` that is already committed — a secret
that has been pushed has to be rotated, not ignored.

That skipped line is the overlay lifecycle rule working, not failing. dev-ready
reports what it did not touch rather than overwriting user-owned files, which is
why the same run cannot silently discard your own edits either.

A stamp that records the retired setup identifier migrates rather than being
refused, and a project that never selected that Enhancement receives the skill
anyway as part of the loop. A loop skill you edited survives untouched and is
reported as divergent. `--dry-run` reports every planned write and deletion
without mutation; a failure restores writes and deletions together; a repeated
successful upgrade plans no further changes. Base Provenance and upstream
application content remain unchanged.

## [0.9.0] — 2026-08-01

### Breaking changes

- **A default project is now lean.** Accepting every prompt default, or running
  `dev-ready init PROJECT --yes` without selection flags, produces the mandatory
  Spec Loop plus the project’s `architecture` and `requirements` documentation
  skeletons. It no longer selects every catalog item. To select everything
  currently available in v0.9, use `--categories all`; this is not the old item
  set because v0.9 adds and retires content, as detailed below.
- **The generated multi-agent scaffold is gone.** Fresh projects no longer
  contain the Handoff Protocol’s Protocol Configuration, seven-role guidance,
  review-gate templates, ticket scaffold, or execution-report skeleton. This
  retirement applies to generated projects only (ADR-020); it did not itself
  change this repository’s development process. ADR-021 independently retired
  the repository’s internal Handoff Protocol four days later. No replacement
  scaffold is generated.
- **Automation using the previous selection interface now stops with exit 2.**
  The old Component-shaped flags are rejected instead of being ignored or
  guessed at. Update scripts as follows:

  Component intent has no one-to-one Category translation: Categories cross
  the former write-location groups. Always pass `--categories` with the exact
  optional Categories the script wants, then pass each matching per-Category
  flag with the exact identifiers to keep. Omitting `--categories` while using
  a per-Category flag selects every other Category, so it is not a safe
  migration. Rebuild the desired item set with this map:

  | Item or former identifier | Category | v0.9 per-Category selection |
  |---|---|---|
  | `setup-all` (new) | Dev | `--dev setup-all` |
  | `security-audit` | Security | `--security security-audit` |
  | `react-doctor` | Quality | `--quality react-doctor` |
  | `webapp-testing` | Quality | `--quality webapp-testing` |
  | `frontend-design` | Design | `--design frontend-design` |
  | former docs-component Stripe reference | Design | `--design design-stripe` |
  | former docs-component Linear reference | Design | `--design design-linear` |
  | `caveman` | Token Optimize | `--token-optimize caveman` |
  | `code-memory` | Token Optimize | `--token-optimize code-memory` |
  | `spec-loop`, `tdd`, `diagnosing-bugs`, `code-review` | Dev structure | Remove the identifier; these are structural parts of the mandatory `spec-loop` development loop |
  | `project-orientation` | Retired | Remove the identifier; the item was retired with no replacement |
  | `mcp-config` | Infrastructure | Remove the identifier; `.mcp.json` is generated automatically when a selected Enhancement needs it |

  For example, “security audit only” is
  `--categories security --security security-audit`; “React Doctor plus code
  memory” is `--categories quality,token-optimize --quality react-doctor
  --token-optimize code-memory`. Dev does not need to appear in `--categories`
  unless `setup-all` is wanted; the development loop is always resolved.

  Common negative-flag migrations depend on what the script kept alongside the
  omitted Component:

  - To preserve the intent of selecting everything currently available, use
    `--categories all`. The resulting set is intentionally different: it adds
    the new `setup-all` Enhancement and cannot restore retired content.
  - To translate the former all-on selection while omitting only MCP and not
    adding `setup-all`, use `--categories security,quality,design,token-optimize
    --token-optimize caveman`. Use `--token-optimize none` only when both Token
    Optimize Enhancements should be absent.
  - To translate the former all-on selection while omitting the document
    templates, keeping the Design skill, and not adding `setup-all`, use
    `--categories security,quality,design,token-optimize --design
    frontend-design`. Use `--design none` only when every optional Design
    Enhancement should be absent. The Default Set’s project-owned architecture
    and requirements skeletons remain on the default path.
  - There is no equivalent that removes every skill: the Spec Loop is mandatory.
    To preserve the former default non-skill content after `--skills none` or
    `--no-skills`, use `--categories design,token-optimize --design
    design-stripe,design-linear --token-optimize code-memory`. If the old script
    also disabled docs or MCP, remove that Category from the list. The project’s
    architecture and requirements skeletons are part of the lean Default Set,
    not independently selectable Enhancements; on an explicit selection path
    they are written when selected Design document references require the docs
    surface.
  - Remove `--no-handoff` and `--no-agents`; the generated Handoff Protocol no
    longer exists.

  `--agents` is still the independent Agent Target selector. Its identifiers
  and `all`/`none` behavior are unchanged.

### Added

- Category-first selection across Dev, Security, Quality, Design, and Token
  Optimize. The interactive flow and non-interactive flags use the same
  manifest-declared Category and item identifiers.
- A mandatory, named `spec-loop` development loop in every project and every
  fresh stamp. The loop now includes the previously missing `implement` step.
- An opt-in `setup-all` Dev Enhancement for changing Spec Loop tracker and
  documentation conventions after generation.
- Individually selectable Stripe- and Linear-inspired design references.

### Changed

- Fresh project stamps use version 5 and record Categories plus the resolved
  development-loop identifier alongside Enhancements, Agent Targets, pins, and
  the managed-file inventory.
- `.mcp.json` is infrastructure: it is generated when a selected Enhancement
  needs project-level MCP configuration and omitted otherwise.
- The former ten-item catalog cap is replaced by a size limit on the Default
  Set. Optional Enhancements are unbounded and off by default.

### Removed

- The generated Handoff Protocol, its Component, and its two flags.
- The `project-orientation` catalog item, whose guidance duplicated the
  auto-loaded root rules.
- Independent selection of `spec-loop`, `tdd`, `diagnosing-bugs`, and
  `code-review`; these are structural parts of the mandatory development loop.
- `mcp-config` as a selectable catalog item.

### Upgrade from v0.8

Run `dev-ready upgrade PATH` with v0.9; no new selection input is required.
Upgrade advances a version 4 stamp to version 5, derives Categories from the
recorded items, records the mandatory Spec Loop, and adds the loop to projects
that previously declined it.

The same transaction deletes untouched obsolete Handoff Protocol files,
`project-orientation` content and Pointer Stubs, and an unneeded base MCP
configuration. A user-edited obsolete file is preserved byte-for-byte and
reported as divergence. `--dry-run` reports every planned write and deletion
without mutation; failure restores writes and deletions together; a repeated
successful upgrade plans no further changes. Base Provenance and upstream
application content remain unchanged.

[0.10.0]: https://github.com/MoofonLi/dev-ready/releases/tag/v0.10.0
[0.9.0]: https://github.com/MoofonLi/dev-ready/releases/tag/v0.9.0
