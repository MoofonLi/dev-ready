# FR-81 – FR-87 — v1.6: Start Skill, Guide Skill, Browser Tool, Secret Scan, deterministic onboarding, and tool-backed Enhancements

Status: **Accepted** by Moofon (2026-12-17) after the `grill-with-docs` session that produced ADR-039. **Amended** 2026-12-17 by Moofon during implementation: FR-81's Start Skill is a Start Script (see FR-81 and ADR-039's amendment).

Version: v1.6.0 · Branch: `v1.6` · Review base: the commit that adds this accepted spec.

Governing decision: **[ADR-039](../../decisions/adr-039-start-guide-browser-tool-and-secret-scan.md)**. Read it first. ADR-002, ADR-003, ADR-008, ADR-009, ADR-016, ADR-022, ADR-023, ADR-030, ADR-031, ADR-032, ADR-033, ADR-034 (as amended), ADR-035 (as amended), ADR-036 (as amended), ADR-037 (as amended), and ADR-038 (as amended) remain binding. Use the `CONTEXT.md` terms **Start Skill**, **Guide Skill**, **Browser Tool**, **Secret Scan**, **Environment Check**, **Session Launch**, **Verify Skill**, **Verification Evidence**, **Deploy Skill**, **Overlay Infrastructure**, **Generation Skill**, **Must-Ask**, **Scenario Bundle**, **Enhancement**, **Catalog Item**, **Flow Selection Criteria**, **Flow Chain**, **Project Guard Rules**, and **Update Mode** exactly.

## Problem Statement

Moofon built a bookstore shop ("新舊書屋") with v1.5.0 from Claude Desktop's Code tab, as a first-time, non-coding owner would. The interview went well; everything after it did not:

1. The first-start commands were handed to him to run by hand. Another dev-ready project held ports `5432` and `1025`, both commands failed with raw Docker errors, and after a partial recovery the containers ran without host ports, so `http://localhost:8000` never answered. Nothing in the project owns starting the app; `/verify` only observes it.
2. Missing tools would only have been described, never installed, even with his consent.
3. After hand-off he did not know what was installed, what `/verify` and `/deploy` do or when to use them, or that the site he saw was still the upstream template, not his shop.
4. He was recommended the `mattpocock` flow although his shop will serve real customers and payments, which is what the `addyosmani` criteria describe; the recommendation is effectively fixed.
5. He picked "extra browser-testing scripts" (`webapp-testing`), which duplicates `/verify`, targets the wrong port, and needs a separate Python Playwright install.
6. Almost every Enhancement is prose the agent may forget; very few bring a program that runs and reports.
7. The weekly upstream bump PR (#20) fails on every run because a unit test hardcodes the base-template commit, so the real generate-and-start gate never runs.

## Solution

- **Start Skill (FR-81).** Every project gets `/start`: a standard-library script that checks Docker (launching Docker Desktop on macOS), finds and names whatever holds a needed port, stops a conflicting Compose project only with consent, runs prestart, brings the app up, proves it answers, and opens the browser. The Generation Skill runs it once, with consent, right after generation; CI dogfoods it.
- **Deterministic onboarding (FR-82).** The Generation Skill runs an Environment Check script, installs missing `uv` and `git` with consent, launches or walks the install of Docker, recommends a flow by fixed rules, and ends with: "this is still the starting template", the Guide Skill map, and — on macOS inside Claude Desktop — a Session Launch that opens the next Code session in the Project Folder with the first prompt prefilled.
- **Guide Skill (FR-83).** Every project gets `/guide`: a script inventories the real project (flow, Flow Chain, installed skills grouped as "you type", "the agent uses", "always on", fixed tools, progress), and the agent explains it in the user's language. The hand-off map uses the same script.
- **Browser Tool, `webapp-testing` removed (FR-84).** Every project is configured with Microsoft's Playwright MCP, run from its official container image at a pinned tag, so the agent can drive and screenshot the running app with only Docker on the host. `webapp-testing` is deleted outright.
- **Secret Scan (FR-85).** gitleaks, from its official container image at a pinned tag, runs as a new `/verify` layer and inside `/deploy` before any push.
- **Tool-backed Enhancements (FR-86).** New Catalog Items `knip` (recommended by default), `ast-grep`, and `prek`, each pinning a real program, wrapped by a short skill, and (for knip and ast-grep) run by `/verify` when installed.
- **`wait-what`, upstream bump unblocked, deferrals recorded (FR-87).** `mattpocock` gains `wait-what` (19 skills); manifest tests stop hardcoding the base-template commit; the base template is bumped through the full CI gate; flow switching and `teach` are recorded as deferred/rejected.

## User Stories

1. As a first-time owner, I want the agent to check my computer for everything dev-ready needs before the interview, so that I never hit a missing-tool error halfway.
2. As a first-time owner without `uv` or `git`, I want the agent to install them for me after I say yes, so that I do not have to follow install instructions myself.
3. As a Mac owner whose Docker Desktop is installed but closed, I want the agent to open it and wait until it is ready, so that start-up does not fail on "Docker is not running".
4. As an owner without Docker, I want a step-by-step walk-through and a re-check when I am done, so that I know when it worked.
5. As an owner describing a shop for real customers with payments, I want the flow recommendation to match what I said, so that I get the flow with security and launch checks.
6. As an owner whose idea is still fuzzy, I want the question-driven flow recommended, so that the agent clarifies before building.
7. As an owner whose project was just generated, I want to be asked once whether to start the app and then see it open in my browser, so that I see a working site immediately.
8. As an owner whose ports are held by another dev-ready project, I want to be told which project holds them and asked whether to stop it, so that I am not left with raw Docker errors.
9. As an owner, I want stopping another project never to delete its database, so that my other work is safe.
10. As an owner whose ports are held by a non-Docker program, I want to be told which program it is and what to do, so that the agent never kills something of mine.
11. As an owner whose containers came up half-broken (running but without host ports), I want `/start` to detect and repair that, so that `http://localhost:8000` answers.
12. As an owner, I want the agent to tell me plainly that the site I see is still the starting template, so that I am not confused about why it is not my shop yet.
13. As an owner finishing setup in Claude Desktop on a Mac, I want to be offered a new Code session already opened in my project folder with the first message typed for me, so that I only press send.
14. As an owner using any other app or system, I want clear manual instructions for opening a new session in the project folder, so that I am not left out.
15. As an owner, I want the hand-off to show the whole map — the order of the flow's steps and every installed skill and tool with one line on when to use it — so that I know what I have.
16. As an owner days later, I want to type `/guide` and hear, in my language, what this project has, where my work stands, and what to do next, so that I never have to remember the hand-off.
17. As an owner, I want `/guide` to reflect what is really installed in my project, so that it stays true after updates or edits.
18. As an owner, I want the agent to be able to open my running site in a real browser, click through it, and save screenshots without me installing Node.js or Chrome, so that `/verify` evidence is always possible.
19. As an owner, I want no duplicate browser-testing option in the interview, so that I am not asked to choose something already built in.
20. As an owner whose shop will hold payment keys, I want every `/verify` to check that no password or key is sitting in my code, so that I do not leak it by accident.
21. As an owner about to go live, I want `/deploy` to refuse to push when a secret is found in my history, so that a leaked key never reaches GitHub.
22. As an owner who added a value the scan wrongly flags, I want a user-owned place to accept it, so that one false alarm does not block me forever.
23. As an owner, I want an optional check that finds unused files and packages the agent left behind, recommended by default, so that my code does not fill with leftovers.
24. As an owner whose agent keeps repeating a code-shape mistake, I want an optional structural rule checker, so that the Guardrail Ratchet can catch what text patterns cannot.
25. As an owner who uses version control, I want an optional commit-time check, so that broken or secret-bearing changes are stopped even outside the agent.
26. As an owner, I want every optional tool I choose to run in `/verify` with a clear PASS, FAIL, or SKIP and reason, so that choosing it actually changes what is checked.
27. As a `mattpocock` user, I want `/wait-what` so that I can ask the agent to re-explain a message that did not land.
28. As the maintainer, I want weekly upstream bump PRs to reach the real generate-and-start CI gate, so that template updates land instead of failing on a hardcoded test.
29. As the maintainer, I want CI to start generated projects through the same Start Skill users get, so that `/start` cannot silently break.
30. As the maintainer, I want every new image tag and package version pinned in `manifest.json`, so that generation stays reproducible (ADR-002).
31. As an existing-project user running Update Mode, I want the Start Skill, Guide Skill, and Browser Tool configuration delivered, with my own edits to those files diffed and asked about, so that updates never overwrite my changes silently.

## Requirements

### FR-81 — Start Skill (ADR-039)

> **Amendment (2026-12-17).** The start logic ships as the **Start Script** `.agents/start/start_app.py`, not as a skill: no `.agents/skills/start/`, no `/start`, and `start` is not reserved. Items 1, 3, and 4 below read accordingly — Overlay Infrastructure ships and inspects the script; the generated `AGENTS.md` Commands line names it, and the script's `ACTION` lines carry the `--stop-conflicting` consent rule; and every first-start instruction tells the user to ask the agent to start the app, or names the script. Item 2's contract and item 5's CI dogfooding are unchanged. Elsewhere in this spec, read "Start Skill" as the Start Script and "`/start`" as asking the agent to start the app.

1. **Overlay Infrastructure.** Add `start` to the built-in skill names (alongside `deploy` and `verify`), materialized unconditionally into `.agents/skills/start/`, verified by inspection, and reserved against Catalog Item id and flow-step collisions. Keep its executable script mode declared like `verify_app.py`.
2. **Script contract** (standard library only, never installs anything, run from the project root as `python3 .agents/skills/start/scripts/start_app.py`):
   - **Docker.** Fail clearly when the `docker` CLI or Compose is missing. When the daemon is not running: on macOS run `open -a Docker` and poll until ready (bounded wait, default 180 s); elsewhere fail with an operating-system-specific hint.
   - **Services and ports.** Resolve the Compose configuration (`docker compose config`) and take the services `docker compose up` starts by default, excluding upstream's Playwright test-runner service; collect their published host ports. Never hardcode the port list.
   - **Conflicts.** For each port not already published by this project's own containers, test whether it is free. When taken, identify the holder: another Compose project (from container labels, reporting project name and working directory) or, best-effort, a non-Docker process (name and PID). Exit with a dedicated "conflict" code listing every holder without changing anything.
   - **Consented stop.** `--stop-conflicting <compose-project>` (repeatable) stops only the named Compose projects with `docker compose -p <name> stop` and then continues. Never `down`, never `-v`, never removes volumes, containers, or images, and never signals non-Docker processes.
   - **Half-broken state.** Detect this project's running containers that lack a declared published port and recreate only those services.
   - **Bring-up.** Run the upstream prestart (`docker compose run --rm backend bash scripts/prestart.sh`), then start the default services (minus the test runner) detached, waiting for health.
   - **Proof.** Confirm `http://localhost:8000/api/v1/utils/health-check/` answers `true` and `/` loads, and that Mailpit answers at `http://localhost:8025`.
   - **Browser.** Open `http://localhost:8000` with the platform opener (`open`, `xdg-open`, or the WSL equivalent) unless `--no-browser`; failure to open is reported, not fatal.
   - **Output.** One `PASS`, `FAIL`, or `ACTION` line per step, ending with the app URL, the Mailpit URL, and the superuser email read from `.env` (never print a password; say where it is set). Distinct exit codes for success, failure, port conflict, and Docker unavailable.
3. **Skill.** `start/SKILL.md` tells the agent when to run it (first start, "start the site", any time the stack is down, before `/verify` live checks), how to relay a conflict to the user and rerun with `--stop-conflicting` only after explicit consent, and, for live reload during development, to keep `docker compose watch` running in a background process when its harness supports one or otherwise tell the user how.
4. **Single first-start instruction.** Every first-start instruction points to `/start`: the generated `AGENTS.md` Commands line, generated `README.md`, `skills/dev-ready/references/setup.md`, the Verify Skill (stack-not-running guidance and the `live_health` SKIP reason), the four-language root READMEs, and all Flow Guides. `AGENTS.md` stays `<= 75` lines for every flow and selection.
5. **CI dogfooding.** The `generate-and-verify` CI job starts the generated project with the Start Skill script (`--no-browser`) in place of its hand-written build/prestart/up/health steps, keeping log capture on failure and `docker compose down -v` teardown.

### FR-82 — Deterministic onboarding in the Generation Skill (ADR-039)

1. **Environment Check.** Ship a POSIX `sh` script inside `skills/dev-ready/` (and so in every Plugin Distribution) that prints stable `key=value` lines: operating system (macOS, Linux, WSL), `uv`, `docker`, Docker daemon running, Docker Compose, `git`, `python3`, and the hosting app (Claude Desktop, Claude Code CLI or IDE, Codex, other) from its environment. It always exits `0` and never installs or changes anything. Confirm the exact Claude Desktop environment signal on a real Claude Desktop session during implementation; if Desktop cannot be told apart reliably, report the host app as unknown.
2. **Consented installs.** Procedure step 2 runs the Environment Check before the interview continues. With explicit consent per tool, the agent installs `uv` (official installer) and `git` (macOS: the Command Line Tools installer; Linux/WSL: the distribution package manager, asking the user to run any command that needs their password); launches an installed-but-stopped Docker Desktop; and, when Docker is absent, gives the official download for the operating system, waits, and re-runs the Environment Check. It never installs silently, and `python3` (needed by `/start` and `/verify`) is covered by the same rule.
3. **Flow recommendation rules (Must-Ask 4).** Recommend from the Must-Ask 2 answer, first match wins: idea still fuzzy or first project → `mattpocock`; real customers, payments, or going live soon → `addyosmani`; large multi-part work the user wants the agent to drive → `superpowers`; otherwise → `mattpocock`. State the reason in one everyday sentence. Record the rules in `references/flows.md` (Reference) and `SKILL.md`; the Comparison text and `choose_when` stay free of skill ids. The Default Set stays `mattpocock`.
4. **Start offer.** After `## Project context`, superuser, flow setup, code-map install, and Git steps, ask once whether to start the app now; on yes, run the Start Skill script. On a port conflict, name the holder and ask before rerunning with `--stop-conflicting`. On success, say in one sentence that the running site is still the starting template and becomes the user's app through the chosen flow.
5. **Hand-off map.** Run the Guide Skill script in the new project and present its map in the Conversation Language: the flow's steps in order, then every installed skill and tool grouped as "you type", "the agent uses", and "always on", one line each on when to use it, including `/start`, `/verify`, `/guide`, and `/deploy`. Keep reply-skill, code-map, and Codex trust guidance.
6. **Session Launch.** Only when the Environment Check reports macOS and Claude Desktop, offer once to open the next session; on yes, run `open "claude://code/new?folder=<percent-encoded absolute Project Folder>&q=<percent-encoded first prompt>"`. The first prompt per flow lives in `references/flows.md` (How to start) in the Conversation Language: `mattpocock` → `/grill-with-docs` followed by the user's own description; `superpowers` and `addyosmani` → the user's own description. Elsewhere, or if the user declines, keep today's manual "open a new session in the Project Folder" instructions. Confirm on a real macOS Claude Desktop session during implementation that the session starts in the Project Folder; if it does not, ship the manual instructions only and record the Session Launch on the roadmap.
7. **Budgets.** `skills/dev-ready/SKILL.md` stays `< 150` lines; detail goes to `references/`.

### FR-83 — Guide Skill (ADR-039)

1. **Overlay Infrastructure.** Add `guide` to the built-in skill names, materialized unconditionally into `.agents/skills/guide/` with a standard-library script, verified by inspection, and reserved against collisions.
2. **Generation-time project map.** At generation, render into the guide skill a data file with what the project cannot otherwise know: flow id and title, the Flow Chain in order, which steps the user types, the selected Enhancements with their plain labels, and the always-on infrastructure (Start, Verify, Guide, Deploy, Stack Skills, Browser Tool, Secret Scan, Agent Guard Hooks, Project Guard Rules). It is dev-ready-owned and refreshed by Update Mode.
3. **Live inventory.** The script merges the map with the live project: skills actually present in `.agents/skills/` (description and invocation type from frontmatter), Browser Tool configuration present, whether the app answers on port 8000, presence of specs, tickets, or plans in the locations the recorded flow uses, and whether the project has commits. It prints English Markdown and never changes anything.
4. **Skill.** `guide/SKILL.md` tells the agent to run the script, translate the result into the Conversation Language recorded in `## Project context`, mark where the work stands in the Flow Chain, and name the single next step.

### FR-84 — Browser Tool and removal of `webapp-testing` (ADR-039)

1. **Pins.** Add a manifest-validated pin for the Playwright MCP container image (`mcr.microsoft.com/playwright/mcp`, tag plus digest; `v0.0.87` was current on 2026-12-17). Never use `--pull=always` or an unpinned tag.
2. **Launcher.** Ship a project-local launcher that resolves the project root from its own location and runs the pinned image over stdio with headless Chromium, the host gateway mapped (`host.docker.internal`, adding the host-gateway mapping on Linux), and the project's `.scratch/evidence/` mounted as the output directory. The app is reached at `http://host.docker.internal:8000` (the built frontend calls its API with relative URLs, so same-origin requests work through that host).
3. **Per-agent configuration.** Render project-scoped MCP configuration pointing at the launcher for Claude (`.mcp.json`) and Codex (`.codex/config.toml`, effective for trusted projects). For Antigravity and IBM Bob, write project-scoped configuration only if their current documentation confirms support during implementation; otherwise they keep their own browser tooling. Record the outcome per agent in the Verify Skill.
4. **Verify Skill.** Prefer the Browser Tool for walking changed flows and capturing screenshots into `.scratch/evidence/`, then the agent's own browser, then the existing `bunx playwright screenshot` path. Ask before the first image download, as today for browser binaries.
5. **Remove `webapp-testing`.** Delete the Catalog Item, its `anthropics/skills` vendored path and snapshot (the pin keeps `frontend-design`), its `items.md` entry, its Scenario Bundle mention in `SKILL.md`, its CLI-spec listing, and its README and Flow Guide mentions. No compatibility shim; `--with webapp-testing` becomes an unknown id (exit `2`).

### FR-85 — Secret Scan (ADR-039)

1. **Pin.** Add a manifest-validated pin for the gitleaks container image (tag plus digest; `v8.30.1` was current on 2026-12-17).
2. **Verify layer.** Add a `secret_scan` layer to `verify_app.py`: scan the working tree's tracked and untracked-but-not-ignored files (including the tracked `.env`), redact findings in output, `FAIL` on any finding, honour a user-owned `.gitleaksignore` for accepted false positives, and `SKIP` with a reason when Docker is not running. Freshly generated projects must scan clean.
3. **Deploy Skill.** Before any push or deployment trigger, scan git history with the same pin; on a finding, stop, explain in plain words, and guide removal and key rotation.
4. **Docs.** The Verify Skill layer table, the Agent Guard Hooks / Standards Source wording in `AGENTS.md` (within budget), and the Guide Skill map mention the Secret Scan.

### FR-86 — Tool-backed Enhancements: `knip`, `ast-grep`, `prek` (ADR-039)

1. **`knip`** — plain label "Find leftover code". Pinned npm dev dependency injected into `frontend/package.json` with a `knip` script (the `react-doctor` pattern), a short dev-ready-authored wrapper skill, a minimal knip configuration that ignores generated client and route-tree files, and a `knip` Verify layer that runs with local Bun and `SKIP`s with a reason without it. Because it needs Bun on the host, the Generation Skill offers to install Bun with consent when `knip` is selected (the `graphify` install-requirement pattern). Recommended by default in the Scenario Bundle; mounted at `review`.
2. **`ast-grep`** — plain label "Structural code rules". Run through `uvx` at a pinned `ast-grep-cli` version (no Bun needed), a wrapper skill teaching the agent to turn recurring code-shape mistakes into ast-grep rules (Guardrail Ratchet), an `sgconfig.yml` plus empty user-owned rule directory, and an `ast_grep` Verify layer that `SKIP`s when there are no rules. Listed, not default; mounted at `review`.
3. **`prek`** — plain label "Checks on every commit". A pinned PyPI install requirement (installed with consent like `graphifyy`), a dev-ready-authored hook configuration running ruff on `backend/`, Biome on `frontend/` (skipped without Bun), and gitleaks at the FR-85 pin, plus a wrapper skill that installs the Git hook after consent when the project is a Git repository. Listed, not default.
4. **Catalog.** All three pins live in `manifest.json`; `items.md` gains their plain labels; the Scenario Bundle default becomes the screen health check, leftover-code finder, and the two reply helpers, plus the security check when the app handles logins, payments, or personal data. `.dev-ready.json` stays v6.

### FR-87 — `wait-what`, upstream bump unblocked, and deferrals (ADR-039)

1. **`wait-what`.** Add `skills/productivity/wait-what` (plus root `LICENSE`) at the current `mattpocock/skills` pin to `mattpocock` `steps` and `paths` (19 skills), synced with `scripts/sync_vendored.py`; it is user-invoked and joins no Flow Chain step. Mention it in the four-language `mattpocock` Flow Guides and generated README.
2. **Pin-shape tests.** Replace exact-commit assertions on the bundled manifest with shape assertions (40-hex commit, non-empty ref), so automated bumps pass unit tests.
3. **Base-template bump.** Bump the base template to the newest upstream commit with `scripts/bump_upstream.py`, re-verify upstream stack claims with `scripts/check_stack_facts.py` on a real generation, and pass the full network and generate-and-verify gate. The reviewer closes PR #20 as superseded.
4. **Roadmap.** Record flow switching for existing projects under Known candidates, and `mattpocock` `teach` (workspace files in the project root) under Explicitly not planned; drop `webapp-testing` from every roadmap mention.

## Implementation Decisions

- **Project-local skills plus scripts, no CLI growth.** Start, Guide, and the Browser Tool launcher live inside generated projects, so they work in every agent without dev-ready installed; the `dev-ready` CLI keeps its single `init` command (ADR-032).
- **Ports are read, never rewritten.** The Start Skill derives ports from the resolved Compose configuration and resolves conflicts only by consented `stop` of the other project; upstream Compose files stay untouched (ADR-022).
- **Containers over host runtimes.** The Browser Tool and Secret Scan run from pinned official images, so the host prerequisite list stays `uv`, Docker, `git` (plus `python3` for project scripts). Only `knip` adds a host tool (Bun), and only when chosen.
- **One inventory source.** The hand-off map and `/guide` call the same script over the same rendered map, so they cannot disagree.
- **Update Mode.** Delivers `start`, `guide`, and the Browser Tool launcher and configuration like other infrastructure skills and `guard.py`: add when absent, replace when unchanged locally, otherwise show the diff and ask. `.gitleaksignore`, ast-grep rules, and Project Guard Rules are user-owned and never overwritten.
- **No compatibility for removals.** dev-ready has no downstream users yet; `webapp-testing` is removed without a migration path.
- **Tool pin bumping stays manual** for container images and npm/PyPI tool versions, as it is today for `react-doctor` and `graphifyy`; commits of vendored repositories keep their automated bump PRs.

## Testing Decisions

Good tests assert observable behaviour at existing public seams, stay offline, and write only inside `tmp_path`. Prefer the highest seam that exercises the behaviour.

- **Generation seam (`test_generate.py`, `test_overlay.py`, `test_inspection.py`, `test_verify.py`).** A generated project contains `start`, `guide`, the Browser Tool launcher and per-agent configuration rendered with the manifest pins, the guide's rendered map matching the selected flow and Enhancements, and no `webapp-testing`; inspection fails generation when any of them is missing; `AGENTS.md` stays `<= 75` lines for every flow and selection.
- **Manifest seam (`test_manifest.py`).** New pins validate and reject malformed tags or digests; `start` and `guide` collide-guard Catalog Item ids and flow steps; `knip`, `ast-grep`, `prek` load with their pins; `mattpocock` has 19 steps; bundled-manifest assertions check pin shape, never a specific commit.
- **Project-script seams (prior art: `test_verify_skill.py`, `test_agent_guard_hooks.py`).** Run `start_app.py`, `guide.py`, and `verify_app.py` as black-box programs in a generated project under `tmp_path`, with a fake `docker` (and opener) on `PATH` recording calls: conflicting Compose project reported with name and exit code and nothing stopped; `--stop-conflicting` issues `stop` only for the named project and never `down` or `-v`; half-broken containers recreated; health proof and output lines; Docker-down paths per platform; guide output grouping and progress signals; `secret_scan`, `knip`, and `ast_grep` layers PASS, FAIL, and SKIP with reasons.
- **Environment Check seam (new, mirrors the above).** Run the shell script with stub executables and environment variables; assert the `key=value` report for present, missing, and not-running cases and for each host app.
- **Generation Skill text seam (`test_generate_skill.py`, `test_flow_selection_criteria.py`, `test_readme_and_flow_guides.py`).** Flow recommendation rules present; Session Launch gated on macOS plus Claude Desktop with per-flow first prompts; start offer, template notice, and Guide map in the procedure; no `webapp-testing`; `SKILL.md < 150` lines; four-language README and Flow Guide structure parity.
- **Vendoring seams (`test_sync_vendored.py`, `test_notices_sync.py`, `test_flow_frontmatter.py`, `test_flow_handoffs.py`).** `wait-what` byte-identical with notice; `anthropics/skills` reduced to `frontend-design`; hand-off closure across all shipped skills.
- **Real environment (network and CI).** `uv run pytest -m network`, real generation plus `check_stack_facts.py`, CI `generate-and-verify` through the Start Skill, the Secret Scan clean on a fresh project, and the Browser Tool loading `http://host.docker.internal:8000` and saving a screenshot on a real machine.

## Implementation order

Each step ends with `uv run pytest` and `uv run ruff check .` green and is one Conventional Commit on branch `v1.6`, made without pushing or touching `main`.

1. **FR-87.2–3 — Unblock upstream bumps:** pin-shape assertions, then bump the base template and re-run network tests and `check_stack_facts.py`. `test: assert manifest pin shape instead of exact commits` · `chore: bump upstream pin to <short-sha>`
2. **FR-81 — Start Skill:** built-in `start`, script, skill, inspection, collision guard, Verify Skill hand-over, first-start instruction changes in `AGENTS.md` and generated README, CI dogfooding, tests. `feat: add the Start Skill to every project`
3. **FR-85 — Secret Scan:** image pin, `secret_scan` layer, Deploy Skill history scan, tests. `feat: scan for leaked secrets in verify and deploy`
4. **FR-84 — Browser Tool and `webapp-testing` removal:** image pin, launcher, per-agent configuration (confirm Antigravity and IBM Bob support), Verify Skill preference order, item and snapshot removal, tests. `feat: configure the Playwright MCP Browser Tool and drop webapp-testing`
5. **FR-86 — `knip`, `ast-grep`, `prek`:** pins, items, wrapper skills, configurations, Verify layers, `items.md`, Scenario Bundle default, tests. `feat: add knip, ast-grep, and prek Enhancements`
6. **FR-83 — Guide Skill:** built-in `guide`, rendered map, script, skill, Update Mode delivery, tests. `feat: add the Guide Skill to every project`
7. **FR-87.1 — `wait-what`:** vendored sync, `mattpocock` steps and paths, notices, tests. `feat: sync mattpocock wait-what`
8. **FR-82 — Generation Skill:** Environment Check script, consented installs, flow recommendation rules, start offer, template notice, Guide map hand-off, Session Launch (confirmed on real macOS Claude Desktop), `references/{setup,flows,items,update}.md`, tests. `feat: make Generation Skill onboarding deterministic`
9. **Docs:** four-language root READMEs and every Flow Guide (lockstep, ADR-033), generated README templates, `docs/requirements.md` (FR-81–FR-87), `docs/architecture.md` (ADR-039 index and modules), `docs/cli-spec.md`, `docs/roadmap.md` (`< 60` lines; FR-87.4), `CHANGELOG.md`; run the full verification list. `docs: record v1.6 Start, Guide, Browser Tool, and Secret Scan`

## Out of Scope

- A `dev-ready start`, `doctor`, `check`, or `upgrade` CLI command (ADR-032).
- Remapping ports or editing upstream Compose files.
- Chrome DevTools MCP, Context7, gstack, rtk, context-mode, and other researched tools not adopted in ADR-039.
- Switching an existing project's Engineering Flow (roadmap candidate).
- `mattpocock` `teach`, `ask-matt`, `pr`, `retro`, `triage`, `to-questionnaire`, `grill-me`, `in-progress/*`, and `misc/*`.
- Automated bump PRs for container image tags and npm/PyPI tool pins.
- Session Launch outside macOS Claude Desktop.
- Publishing `v1.6.0` (handled after review via the `release` skill).

## Further Notes

- **Real-machine checks need Moofon's Mac.** The Session Launch (FR-82.6) and the Browser Tool's host-gateway reach (FR-84.2) cannot be proven in CI; the implementing session runs them on macOS and records the outcome in the commit message. If either fails, ship the documented fallback rather than an unproven path.
- **Line budgets.** `AGENTS.md <= 75` (mattpocock sat at 74 in v1.5; replace the first-start line rather than adding lines), `skills/dev-ready/SKILL.md < 150`, `docs/roadmap.md < 60`.
- **Freshly generated projects must pass their own checks:** the Secret Scan clean, knip clean on the untouched template (configure ignores rather than editing upstream source), and `/start` green in CI.
- **Never edit vendored snapshots by hand** (FR-16); use `scripts/sync_vendored.py`.

## Review checklist (for the reviewing session)

- [ ] The Start Script (`.agents/start/start_app.py`, not a skill) and the `guide` skill ship unconditionally and are inspected; `guide` is collision-guarded; the Start Script resolves ports from Compose, reports holders, stops only with `--stop-conflicting`, never runs `down` or `-v`, repairs half-broken containers, proves health, and opens the browser; CI starts generated projects through it.
- [ ] Every first-start instruction (generated `AGENTS.md` and README, `setup.md`, Verify Skill, root READMEs, Flow Guides) points to the Start Script or to asking the agent to start the app, and no `/start` remains.
- [ ] The Environment Check script reports every key, never changes anything, and the Generation Skill installs only with consent, applies the flow recommendation rules, offers the start, states the template notice, shows the Guide map, and gates the Session Launch on macOS plus Claude Desktop with a confirmed real-machine result or the manual fallback.
- [ ] The Browser Tool runs the pinned Playwright MCP image through the project launcher for Claude and Codex (and Antigravity and IBM Bob only where confirmed); `webapp-testing` is gone everywhere.
- [ ] The Secret Scan pin runs in `/verify` (fresh projects clean, `.gitleaksignore` honoured, SKIP without Docker) and in `/deploy` before any push.
- [ ] `knip` (default-recommended), `ast-grep`, and `prek` are pinned Catalog Items with wrapper skills and, for knip and ast-grep, Verify layers; `items.md` and the Scenario Bundle match.
- [ ] `mattpocock` has 19 skills including byte-identical `wait-what`; bundled-manifest tests assert pin shape; the base template is bumped through the full gate.
- [ ] `AGENTS.md <= 75` lines across all flows and selections, `SKILL.md < 150`, `roadmap.md < 60`; four-language READMEs and Flow Guides in lockstep.
- [ ] `uv run pytest`, `uv run ruff check .`, `sync_vendored.py --check`, `sync_design_references.py --check`, `check_notices_sync.py`, `uv run pytest -m network`, and real generation + `check_stack_facts.py` all pass.
