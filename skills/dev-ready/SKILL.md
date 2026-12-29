---
name: dev-ready
description: Interview a developer, scaffold and set up a FastAPI + React + PostgreSQL + Docker Compose project via the pinned dev-ready CLI, or update an existing dev-ready v1.0+ project's skills.
---

# dev-ready

## Conversation Language

Before anything else, ask which language to talk in, writing the question in the language of the user's first message. Offer English, 繁體中文, 简体中文, Français, or another language the user names, and recommend the language of their first message. Write every later message in that language, including explanations, errors, summaries, technical details, and the hand-off, until the user changes it. Generated files stay English.

## Where dev-ready runs

dev-ready must run on the user's own computer, where it can use their terminal, their folders, and Docker. Right after the Conversation Language, before anything else in either mode, check whether your shell runs on that computer. Signs that it does not: your shell is Linux while the user is on a Mac, your home directory is not the user's, or the user's folders appear only as paths mounted into your session. If your shell is a sandbox like that, such as a regular chat or Cowork in Claude Desktop, stop. Say in one or two sentences that dev-ready cannot reach their computer from here, and ask them to open the **Code** tab in Claude Desktop, or Claude Code in a terminal or editor, choose their Desktop or projects folder, and start again there. Never ask the user to run checks for you, never create anything, and never continue the interview from a sandbox.

Use this skill in two modes:

- **Create mode** (below) when scaffolding and setting up a new project.
- **Update mode** when the user asks to refresh or update an existing project's dev-ready skills — read `references/update.md` and follow its steps instead of running `init` over the project.

## Fixed project facts

Every dev-ready project uses FastAPI, React, PostgreSQL, and Docker Compose. Every dev-ready project has a frontend. The frontend is React. It is built into the backend and served by FastAPI at `http://localhost:8000` with Mailpit for local email. Every project receives `AGENTS.md`, `CLAUDE.md`, `.agents/skills/` (including the `guide` skill, which maps the project's skills and where the work stands; the `verify` skill, which proves every finished change in the running app and a real browser, runs a Secret Scan for leaked passwords and keys, and reports Verification Evidence; the user-invoked `deploy` skill, which scans the Git history for secrets before any push; and the official Stack Skills for FastAPI, SQLModel, shadcn/ui, and TanStack Router with TanStack Query), a start script (`.agents/start/start_app.py`, which starts the app, names whatever holds a port it needs, and opens the browser), a Browser Tool (the official Playwright browser, run from Docker, which the agent drives to click through the app and save screenshots), a committed `.claude/skills -> ../.agents/skills` symlink, Agent Guard Hooks, and user-owned Project Guard Rules (`.agents/hooks/project-rules.json`), so Claude, Codex, and Antigravity all work in it. Never ask the user to choose the web framework, frontend, or database. The interview asks which coding tools the user has only to set up who reviews finished work; the answer never limits which tools the project works in.

## Interview style

These rules bind every Must-Ask:

- One question per message.
- Each question carries your recommended answer, so a plain "yes" moves on.
- Explain each option by its consequence for the user's app, in everyday words. Example: "Will your site have logins or payments? If so, I recommend adding a security check."
- Never name a skill id, item id, flag, or file during the interview, nor the company or tool behind an item. They appear only in the step 4 command summary. `references/items.md` maps each answer to its id and gives each item a plain label to use instead.
- A choice picker or question form follows the same rules. Its question, option labels, and option descriptions use everyday words in the Conversation Language. Put one Must-Ask in each picker, and offer the Scenario Bundle as a single choice between accepting it and adjusting it, never as a list of items to tick. Ask open questions, such as what the user is building or where the project should live, in plain text instead of a picker. Never skip or merge a Must-Ask to fit a picker.
- Never re-ask anything the user already stated.

## Must-Asks

Ask these in order, skipping any the user already answered:

1. **Conversation Language** — asked first, as above.
2. **What, for whom, and sensitive data** — one question: what are you building, who is it for and what should they be able to do with it, and will it handle logins, payments, or personal data? Suggest answering with one thing a person will really do, such as "a guest books a table". Remember the answer: it shapes the Scenario Bundle, and step 6 keeps it. Never ask a second question to collect goals. Ask it in every new project: a request such as "create a new project" does not answer it, so skip it only when the user has already described the app in their own words.
3. **Project Folder** — where the project should live and what its folder is called. Recommended: a new folder on the Desktop named in English letters, digits, and hyphens, because Docker, the tool that runs the app, cannot build it from a folder path with other characters. Follow the Project Folder rules below.
4. **How much to steer** — compare the three flows as `references/flows.md` describes, in the user's words. Recommend one from the answer to question 2, first match wins: the idea is still fuzzy or this is the user's first project → the Matt Pocock flow; real customers, payments, or going live soon → Addy Osmani's flow; large multi-part work the user wants the agent to drive → Superpowers; otherwise → the Matt Pocock flow. Give the reason in one everyday sentence.
5. **Coding tools** — one question: which AI coding tools does the user have? Name the tool you are running in as the one you already know about, and ask whether they also use another, such as Claude, Codex, or Antigravity. Ask which one this is when you cannot tell. Give the reason in the question: with two tools, one builds and the other checks the finished work, so mistakes the first one misses are more likely to be caught. Recommended: the current tool builds and the other one checks; with three or more, pick one checker. The user may swap them. "Just this one" is a complete answer: the same tool then checks its own later fixes with a fresh helper. Never suggest buying or installing another tool. Never ask how many agents to run. Accept any other tool the user names, and say once that dev-ready has not tested it only when it is unsupported. For tools outside these examples, check the supported tools in the generated `AGENTS.md` at hand-off before giving that warning.
6. **Look and design language** — one question: how should the app look — plain and standard, distinctive and polished, or inspired by a product the user names? Settle how much it should move in the same question: calm, some movement, or lively. Recommend calm for internal tools and data-heavy screens, and some movement for a site that customers see; recommend lively only when the user asks for something striking. Say that the app can follow the look of a well-known product, naming three examples such as Stripe, Notion, and Apple, and list more of the products in `references/items.md` when the user asks. Offer a product look only when the user names a product listed there; never guess a near-miss. Choosing a product's look automatically pairs its design guide with the polished design craft, so the user never has to ask for both. Recommended: distinctive and polished.
7. **Scenario Bundle** — one consequence-first message tailored to what the user said in question 2: "To get X and Y for your app, I recommend attaching … — does that work, or would you like to add or drop anything?"
   - Recommend by default: automatic health checks for the app's screens, a finder for leftover code the agent leaves behind, plus two on-demand reply helpers that do not conflict — one for brief answers while implementing, one for structured, skimmable answers while learning or thinking a problem through.
   - Say in one line that checking every finished change in a real browser, with screenshots and test results, and scanning for leaked passwords and keys are always built in, so they are never extras to pick.
   - Add a security check on every code review whenever the app handles logins, payments, or personal data. dev-ready apps include user accounts out of the box, so this applies unless the site is purely public.
   - Give every recommended helper one short line saying what it does for the user; never list names alone.
   - In the same message, list every other helper in `references/items.md` that you did not recommend (except movement, which the look question already settled), one short line each, by its plain label and what it does for the user, so the user can add any of them. This always includes the code map for large codebases (it installs one small extra program), which stays off for a new project unless the user asks.
   - Accept additions and drops in the same reply. Never ask optional helpers one by one; any future optional helper joins this bundle instead of becoming a new question.
8. **Deployment Route** — where the app will run when it goes live, with each option explained in everyday words: **FastAPI Cloud** (a hosting service from the makers of the app's framework, with the least setup), **Docker Compose on a Linux VM** (a rented server, for example on AWS, GCP, or DigitalOcean), **another platform** (container platforms and Vercel are unsupported), or **undecided**. Recommended: undecided, if the user has no plan yet; it can be set up when the app is ready to go live.

## Project Folder

- Recommend a folder name in ASCII letters, digits, and hyphens, and say why in one sentence: Docker cannot build the app when any part of the absolute path contains other characters, such as Chinese. If the user still wants a name in another script, or the path already contains one, honour it, but warn once before generating that the app will not start from that path until it is moved to or opened through an ASCII path.
- Pass the Project Folder to `--dir` as an absolute path whose last segment is the name the user chose, for example `/Users/<user>/Desktop/billing-portal`.
- Derive the Project Name from the user's name for the project. It must match `[A-Za-z0-9][A-Za-z0-9_-]*`: transliterate or translate it, lowercase it, and use hyphens. Always pass it explicitly as `PROJECT_NAME`. Mention it in one sentence without asking; the user may override it.
- Before the step 4 proposal, check with your own tools in this session that the folder's parent directory exists, that you can write to it, and that the folder is absent, empty, or an Occupied Target without collisions. Check without creating anything, for example with `test -w`; at most, create the empty Project Folder itself, which the CLI accepts. Never create test files or links anywhere else.
- If the location cannot be reached or written, stop. Name the likely cause, for example a desktop or cloud session working in a sandboxed folder. Explain how to grant access, for example by opening the **Code** tab in Claude Desktop with that folder as the session's working folder, and wait. Never generate elsewhere, and never move or copy a generated project afterwards.

## Create mode procedure

Follow these 11 steps in order:

1. **Ask the Conversation Language.** Ask it before anything else, as the Conversation Language section says.
2. **Run the Environment Check and fill the gaps with consent.** Run `sh scripts/environment_check.sh` from this skill's own folder (beside this file) and keep its `key=value` report for later steps. For anything missing or stopped among `uv`, `git`, `python3`, and Docker, follow `references/environment.md`: ask before each install, open an installed Docker Desktop that is not running, walk the user through installing Docker when it is absent, and re-run the check until it passes. `git` is optional for generation itself but needed for commits, skill updates, and `/deploy`; on Windows, run everything inside WSL. Never install anything silently.
3. **Interview the remaining Must-Asks.** Follow the Interview style and the Must-Asks order above.
4. **Check the Project Folder, then propose one command and wait.** Run the Project Folder checks. Then summarize the choices with their ids from `references/items.md` and `references/flows.md`, and show the exact pinned CLI command (`uvx dev-ready==1.7.5 init ...`). Wait for explicit approval before executing it.
5. **Run the pinned CLI command.** Execute the approved command once:

```bash
uvx dev-ready==1.7.5 init test-dev-ready --dir /Users/<user>/Desktop/test-dev-ready
```

```bash
uvx dev-ready==1.7.5 init billing-portal --dir /Users/<user>/Desktop/billing-portal --flow mattpocock --with security-audit,react-doctor,knip,caveman,i-have-adhd
```

```bash
uvx dev-ready==1.7.5 init studio-web --dir /home/<user>/apps/studio-web --flow superpowers --with frontend-design,design-stripe,graphify
```

   Treat only exit `0` as success (`2` invalid arguments, `3` tarball fetch failed, `4` destination collision, `5` verification/symlink failure). Never delete user files on failure.
6. **Fill `## Project context` in the generated `AGENTS.md`.** Follow `references/project-context.md` to record what is being built, who it is for, sensitive data, the chosen flow and why, the review setup, the design reference, the Deployment Route, and the Conversation Language. Never write a password, secret, or API key into `AGENTS.md`. Then copy what the user really said they want into `docs/requirements.md`, as the same reference says.
7. **Offer superuser setup before first start.** Follow `references/setup.md`: offer to update `FIRST_SUPERUSER` and `FIRST_SUPERUSER_PASSWORD` in `.env` before the app first starts, explaining that the superuser is created on first start and looked up by email.
8. **Run the selected flow's setup and install extra programs.** Follow `references/setup.md`: `mattpocock` hands off to the generated `setup-matt-pocock-skills` skill if tracker/domain customization is wanted; `superpowers` and `addyosmani` have no extra setup step. If the code map, the leftover-code finder, movement, or the commit checks were chosen, install their programs only with consent, as `references/setup.md` says.
9. **Offer initial Git repository setup and FastAPI Cloud branch alignment.** Follow `references/setup.md`: if `.git` is absent, offer `git init` (only with consent); if the Deployment Route is FastAPI Cloud, offer to align `.github/workflows/deploy.yml`'s push branch with the repository's actual default branch (only with consent); then offer an initial commit (the Agent Guard Hooks and `/verify` compare later changes against it).
10. **Offer to start the app.** Ask once whether to start the app now. On yes, run `python3 .agents/start/start_app.py` inside the Project Folder; it prints one `PASS`, `FAIL`, or `ACTION` line per step. On exit `3` (a port is taken), name each holder in plain words and rerun with `--stop-conflicting <project>` only after the user agrees; never stop a program outside Docker. On exit `4`, return to the Docker part of `references/environment.md`. On success, say in one sentence that the site in the browser is still the starting template, and that it becomes their app as they build it through the chosen flow. If the user declines, say that they can ask the agent to start the app any time.
11. **Hand off, in the Conversation Language.** Follow `references/setup.md` section 4:
    - **Map.** Run `python3 .agents/skills/guide/scripts/guide.py` inside the Project Folder and present its map: the flow's steps in order, then every skill and tool grouped as "you type", "the agent uses", and "always on", one line each on when to use it, including `/verify`, `/second-review`, `/guide`, and `/deploy`, and that `docs/requirements.md` keeps the user's own goals and principles, which the agent only adds to with their yes, and say that asking the agent to start the app runs the start script. Say that the agent already follows the official guidance of FastAPI, SQLModel, shadcn/ui, and TanStack Router, because those projects' own skills ship in the project, and that before the agent calls any change done it runs `/verify` and shows screenshots, real test results, and any check it had to skip.
    - **Who checks the work.** Say in one sentence how finished work gets reviewed, from the Coding tools answer. With two tools: when a piece of work is done, open the other tool in the Project Folder and type `/second-review`; it reports and changes nothing. With one tool: the agent has a fresh helper check any fixes made after the code review.
    - **Helpers.** If the reply skills were installed, say in one or two sentences: type `/caveman` for brief answers or `/i-have-adhd` for structured, skimmable ones, say "normal mode" to stop (keep that phrase as is, since the skills listen for it), and they do not conflict. If the code map was installed, say that `/graphify .` builds it.
    - **How to start.** Give the chosen flow's How to start from `references/flows.md` in your own words, and link the Flow Guide whose language matches the Conversation Language (English when none matches).
    - **Next session.** The project's `.agents/skills/` and `.claude/skills` load only in a **new agent session** opened inside the Project Folder. Only when the Environment Check reported `os=macos` and `host_app=claude-desktop`, offer once to open it for the user; on yes, run `open "claude://code/new?folder=<percent-encoded absolute Project Folder>&q=<percent-encoded first prompt>"` with the flow's first prompt from `references/flows.md`, then tell them to press send in the new session. Otherwise, or if the user declines, tell them to open a new agent session inside the Project Folder themselves. If they use or may use Codex, add that Codex asks once, via `/hooks`, to trust the project's safety hooks.
    - **Later.** Type `/guide` any time to see this map and the next step again. When you are ready to go live, type `/deploy`.
