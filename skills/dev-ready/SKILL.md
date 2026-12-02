---
name: dev-ready
description: Interview a developer, scaffold and set up a FastAPI + React + PostgreSQL + Docker Compose project via the pinned dev-ready CLI, or update an existing dev-ready v1.0+ project's skills.
---

# dev-ready

## Conversation Language

Before anything else, ask which language to talk in, writing the question in the language of the user's first message. Offer English, 繁體中文, 简体中文, Français, or another language the user names, and recommend the language of their first message. Write every later message in that language, including explanations, errors, summaries, technical details, and the hand-off, until the user changes it. Generated files stay English.

Use this skill in two modes:

- **Create mode** (below) when scaffolding and setting up a new project.
- **Update mode** when the user asks to refresh or update an existing project's dev-ready skills — read `references/update.md` and follow its steps instead of running `init` over the project.

## Fixed project facts

Every dev-ready project uses FastAPI, React, PostgreSQL, and Docker Compose. Every dev-ready project has a frontend. The frontend is React. It is built into the backend and served by FastAPI at `http://localhost:8000` with Mailpit for local email. Every project receives `AGENTS.md`, `CLAUDE.md`, `.agents/skills/` (including the user-invoked `deploy` skill), and a committed `.claude/skills -> ../.agents/skills` symlink. Never ask the user to choose the web framework, frontend, database, or coding agent.

## Interview style

These rules bind every Must-Ask:

- One question per message.
- Each question carries your recommended answer, so a plain "yes" moves on.
- Explain each option by its consequence for the user's app, in everyday words. Example: "Will your site have logins or payments? If so, I recommend adding a security check."
- Never name a skill id, item id, flag, or file during the interview. They appear only in the step 4 command summary. `references/items.md` maps each answer to its id.
- Never re-ask anything the user already stated.

## Must-Asks

Ask these in order, skipping any the user already answered:

1. **Conversation Language** — asked first, as above.
2. **What and for whom** — one question: what are you building, and who is it for?
3. **Project Folder** — where the project should live and what its folder is called. Recommended: a new folder on the Desktop named in English letters, digits, and hyphens, because Docker, the tool that runs the app, cannot build it from a folder path with other characters. Follow the Project Folder rules below.
4. **Sensitive data** — will the app handle logins, payments, or personal data? If so, recommend adding a security check.
5. **How much to steer** — compare the three flows as `references/flows.md` describes, in the user's words. Recommended: the Matt Pocock flow when the user is unsure.
6. **Look and design language** — one question: how should the app look — plain and standard, distinctive and polished, or like a product the user names? The last two can combine. Offer a product look only when the user names a product listed in `references/items.md`; never guess a near-miss. Recommended: distinctive and polished.
7. **React quality tooling** — one question that offers both automatic health checks for the app's screens and testing in a real browser. Recommended: yes.
8. **Reply skills** — one message that describes two optional skills: one makes the agent answer briefly, useful while implementing; the other makes answers structured and easy to skim, useful while learning or thinking a problem through. Say that they do not conflict: once installed, the user switches each on when the moment calls for it. This is not a choice between them. Ask whether to install both, one, or neither. Recommended: install both.
9. **Code map** — ask: "Do you want the agent to keep a map of your code so it finds things faster as the project grows? This installs one small extra program." Recommended: no, for a new or small project.
10. **Deployment Route** — where the app will run when it goes live, with each option explained in everyday words: **FastAPI Cloud** (a hosting service from the makers of the app's framework, with the least setup), **Docker Compose on a Linux VM** (a rented server, for example on AWS, GCP, or DigitalOcean), **another platform** (container platforms and Vercel are unsupported), or **undecided**. Recommended: undecided, if the user has no plan yet; it can be set up when the app is ready to go live.

## Project Folder

- Recommend a folder name in ASCII letters, digits, and hyphens, and say why in one sentence: Docker cannot build the app when any part of the absolute path contains other characters, such as Chinese. If the user still wants a name in another script, or the path already contains one, honour it, but warn once before generating that the app will not start from that path until it is moved to or opened through an ASCII path.
- Pass the Project Folder to `--dir` as an absolute path whose last segment is the name the user chose, for example `/Users/<user>/Desktop/billing-portal`.
- Derive the Project Name from the user's name for the project. It must match `[A-Za-z0-9][A-Za-z0-9_-]*`: transliterate or translate it, lowercase it, and use hyphens. Always pass it explicitly as `PROJECT_NAME`. Mention it in one sentence without asking; the user may override it.
- Before the step 4 proposal, check with your own tools in this session that the folder's parent directory exists, that you can write to it, and that the folder is absent, empty, or an Occupied Target without collisions.
- If the location cannot be reached or written, stop. Name the likely cause, for example a desktop or cloud session working in a sandboxed folder. Explain how to grant access, for example by choosing that folder as the session's working folder, and wait. Never generate elsewhere, and never move or copy a generated project afterwards.

## Create mode procedure

Follow these 10 steps in order:

1. **Ask the Conversation Language.** Ask it before anything else, as the Conversation Language section says.
2. **Check prerequisites (`uv`, Docker, and `git`).** Verify which of `uv`, `docker` (`docker compose`), and `git` are installed (`git` is optional for generation itself, needed for an initial commit, skill updates, or `/deploy`; Docker is needed to run the stack; on Windows, run everything inside WSL). Tell the user clearly how to install anything missing, and never install tools silently.
3. **Interview the remaining Must-Asks.** Follow the Interview style and the Must-Asks order above.
4. **Check the Project Folder, then propose one command and wait.** Run the Project Folder checks. Then summarize the choices with their ids from `references/items.md` and `references/flows.md`, and show the exact pinned CLI command (`uvx dev-ready==1.2.0 init ...`). Wait for explicit approval before executing it.
5. **Run the pinned CLI command.** Execute the approved command once:

```bash
uvx dev-ready==1.2.0 init test-dev-ready --dir /Users/<user>/Desktop/test-dev-ready
```

```bash
uvx dev-ready==1.2.0 init billing-portal --dir /Users/<user>/Desktop/billing-portal --flow mattpocock --with security-audit,react-doctor,webapp-testing,caveman,i-have-adhd
```

```bash
uvx dev-ready==1.2.0 init studio-web --dir /home/<user>/apps/studio-web --flow superpowers --with frontend-design,design-stripe,graphify
```

   Treat only exit `0` as success (`2` invalid arguments, `3` tarball fetch failed, `4` destination collision, `5` verification/symlink failure). Never delete user files on failure.
6. **Fill `## Project context` in the generated `AGENTS.md`.** Follow `references/project-context.md` to record what is being built, who it is for, sensitive data, the chosen flow and why, the design reference, the Deployment Route, and the Conversation Language. Never write a password, secret, or API key into `AGENTS.md`.
7. **Offer superuser setup before first start.** Follow `references/setup.md`: offer to update `FIRST_SUPERUSER` and `FIRST_SUPERUSER_PASSWORD` in `.env` before `prestart.sh` runs, explaining that the superuser is created on first start and looked up by email.
8. **Run the selected flow's setup and the code-map install.** Follow `references/setup.md`: `mattpocock` hands off to the generated `setup-matt-pocock-skills` skill if tracker/domain customization is wanted; `superpowers` and `addyosmani` have no extra setup step. If the code map was chosen, install its program only with consent, as `references/setup.md` says.
9. **Offer initial Git repository setup and FastAPI Cloud branch alignment.** Follow `references/setup.md`: if `.git` is absent, offer `git init` (only with consent); if the Deployment Route is FastAPI Cloud, offer to align `.github/workflows/deploy.yml`'s push branch with the repository's actual default branch (only with consent); then offer an initial commit.
10. **Hand off, in the Conversation Language.** Give the first-start commands:
    - `docker compose run --rm backend bash scripts/prestart.sh`
    - `docker compose watch` (app at `http://localhost:8000`, Mailpit at `http://localhost:8025`)
    Say to start Docker first and to run both commands inside the Project Folder. Tell the user to open a **new agent session** inside the Project Folder so its `.agents/skills/` and `.claude/skills` load cleanly. Give the chosen flow's How to start from `references/flows.md` in your own words, and link the Flow Guide whose language matches the Conversation Language (English when none matches). If the reply skills were installed, say in one or two sentences: type `/caveman` for brief answers or `/i-have-adhd` for structured, skimmable ones, say "normal mode" to stop (keep that phrase as is, since the skills listen for it), and they do not conflict. Then tell the user: when you are ready to go live, type `/deploy`.
