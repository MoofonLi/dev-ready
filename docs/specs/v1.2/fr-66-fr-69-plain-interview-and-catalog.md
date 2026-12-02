# FR-66 – FR-69 — v1.2: a plain-language interview, a reachable Project Folder, flow teaching, and a fuller catalog

Status: **Accepted** by Moofon (2026-12-02) after the `grill-with-docs` session that produced ADR-035.

Version: v1.2.0 · Branch: `v1.2` · Review base: the commit that adds this file.

Governing decision: **ADR-035**. Read it first. ADR-002, ADR-008, ADR-009, ADR-016 (as amended), ADR-024 (as amended), ADR-031, ADR-032, ADR-033, and ADR-034 remain binding. Use the `CONTEXT.md` terms **Conversation Language**, **Project Folder**, **Project Name**, **Flow Selection Criteria**, and **Must-Ask** exactly.

## Problem Statement

Moofon, a non-engineer, tested v1.1.0 end to end in Claude Desktop. The interview started in his language and then drifted back to English. It asked about flows using skill ids and phrases like "`chain` entry", which told him nothing about which flow to choose. It felt like a technical form, not a conversation. He named the project "測試devReady" and asked for his Desktop. The agent renamed the project to `dev-ready-test` and generated it inside its own session folder. Moving it afterwards produced `測試devReady/dev-ready-test`. After he chose `mattpocock`, nothing told him how to start using it. The optional catalog offers only four skills besides design references. Two shipped skills, `wayfinder` and `interview-me`, also call skills that are not shipped (`prototype`, `idea-refine`).

## Solution

- **The Conversation Language comes first.** The skill asks for it before anything else and keeps every message in it.
- **The interview is plain.** It asks one question at a time, gives a recommendation each time, and explains each choice by its consequence. Skill ids appear only in the final command.
- **The Project Folder is honoured.** The folder keeps the name the user gave it, in any script. The skill derives the ASCII Project Name and mentions it. It checks that it can write to the folder before generating, and stops if it cannot.
- **Flow choice is a plain comparison.** It says who decides the next step, what each flow suits, and where its work ends. After generation, the skill explains how to start in a few sentences and links the Flow Guide in the user's language.
- **The catalog grows.**
  - `mattpocock` gains `prototype`, and `addyosmani` gains `idea-refine`.
  - `--with` regains `caveman` and `i-have-adhd`, and gains `graphify`. The interview says what each does and asks whether to install it.

## User Stories

1. As a user, I want the agent's first question to be which language to use, so that I am never left reading English I did not choose.
2. As a user, I want to pick from English, 繁體中文, 简体中文, Français, or type another language, so that the choice is quick.
3. As a user, I want every later message, including technical explanations and error reports, in my chosen language, so that the conversation never drifts back to English.
4. As a user who reopens the generated project in a new session, I want the agent there to keep my language, so that I do not have to ask again.
5. As a user, I want to be asked one question at a time, so that I am not overwhelmed.
6. As a user, I want each question to come with a recommended answer, so that I can just say "yes" when I am unsure.
7. As a non-engineer, I want each option explained by what it means for my app, so that I can decide without knowing the jargon.
8. As a non-engineer, I want skill ids and flags kept out of the conversation until the final command, so that the interview reads like a conversation.
9. As a user, I want the two React quality tools offered as one question, so that the interview is shorter.
10. As a user, I want to name my project folder in my own language, such as "測試devReady", and get exactly that folder, so that my files are where I expect.
11. As a user, I want to be told in one sentence what internal English project name was chosen, so that I am not surprised by it later.
12. As a user, I want the agent to ask where to put the project and to use the full path, so that it does not land in a working or session folder.
13. As a Claude Desktop user, I want the agent to check that it can write to my chosen folder before generating, so that it does not quietly generate somewhere else.
14. As a user whose agent cannot reach my folder, I want to be told plainly how to give it access, so that I can fix it and continue.
15. As a user, I want the agent never to generate in one place and move the result, so that I do not get an extra nested folder.
16. As a user choosing a flow, I want to know who decides the next step (me or the agent), what each flow suits best, and where its work ends, so that I can choose.
17. As an unsure user, I want a default recommendation (`mattpocock`), so that I can move on.
18. As a user who just chose a flow, I want three to five sentences in my language on how to start, so that I know what to type first.
19. As a user, I want a link to my flow's guide in my language, so that I can read more.
20. As a reader of a Flow Guide, I want its introduction written in the same plain register as the interview, so that both say the same thing.
21. As a `mattpocock` user running `/wayfinder`, I want `/prototype` available, so that prototype tickets work.
22. As an `addyosmani` user finishing `/interview-me`, I want `/idea-refine` available, so that its hand-off works.
23. As a user, I want to be told what `caveman` does (brief replies, for example while implementing) and asked whether to install it, so that I can decide.
24. As a user, I want to be told what `i-have-adhd` does (structured, skimmable replies, for example while learning or thinking a problem through) and asked whether to install it, so that I can decide.
25. As a user, As a user who installed them, I want to be told at hand-off how to switch each on and off, and that they do not conflict, so that I use them per situation instead of picking one.
26. As a user with a growing codebase, I want the option of a local code map (`graphify`), so that the agent finds things faster.
27. As a user choosing `graphify`, I want to be asked before its program is installed, and to get a pinned version, so that nothing is installed silently or unpinned.
28. As a v1.1 project owner, I want Update Mode to bring in `prototype` or `idea-refine`, so that my flow's hand-offs work without regenerating.
29. As a maintainer, I want tests that fail when a shipped skill's hand-off names a skill the flow does not ship, so that this gap cannot return unnoticed.

## Requirements

### FR-66 — Conversation Language and a plain interview (ADR-035)

1. `SKILL.md` opens with a rule placed above the procedure. Before anything else, ask the Conversation Language with the options English, 繁體中文, 简体中文, Français, or another language. Write every later message in that language, including explanations, errors, summaries, and the hand-off, until the user changes it.
2. Procedure step 1 becomes "Ask the Conversation Language". The current "match naturally, do not ask" wording is removed.
3. An **interview style** section in `SKILL.md` binds every Must-Ask:
   - One question per message.
   - Each question carries the skill's recommended answer, so a plain "yes" moves on.
   - Explain each option by its consequence for the user's app, in everyday words. Example: "Will your site have logins or payments? If so, I recommend adding a security check."
   - Never name a skill id, item id, flag, or file during the interview. They appear only in the step-4 command summary.
   - Never re-ask anything the user already stated.
4. Must-Ask order:
   1. Conversation Language
   2. what is being built and for whom (one question)
   3. Project Folder (see FR-67)
   4. sensitive data
   5. how much the user wants to steer (the flow, see FR-68)
   6. interface ambition and design language
   7. React quality tooling, asked as one question that offers `react-doctor` and `webapp-testing` together (recommended: yes)
   8. two optional reply skills, `caveman` and `i-have-adhd` (see FR-69)
   9. code map (see FR-69)
   10. Deployment Route
5. `references/items.md` gives each item a plain, consequence-first sentence that the skill can use in the interview. It keeps the ids for the command.
6. `references/project-context.md`: the Communication line records the Conversation Language.

### FR-67 — The Project Folder (ADR-035)

1. The skill asks where the project should live and passes `--dir` as an **absolute path** whose last segment is the name the user gave, in any script (for example `/Users/<user>/Desktop/測試devReady`).
2. The skill derives the Project Name from the user's name for the project. It must match `[A-Za-z0-9][A-Za-z0-9_-]*`: transliterate or translate it, lowercase it, and use hyphens. It always passes the Project Name explicitly as `PROJECT_NAME`, and mentions it in one sentence without asking. The user may override it.
3. Before step 4's command proposal, the skill verifies, using its own tools in this session:
   - the Project Folder's parent directory exists
   - the session can write to that parent
   - the Project Folder is absent, empty, or an Occupied Target without collisions (ADR-031)
4. If the location cannot be reached or written, the skill stops. It names the likely cause, for example a desktop or cloud session working in a sandboxed folder. It explains how to grant access, for example by choosing that folder as the session's working folder, and waits. It never generates elsewhere, and it never moves or copies a generated project afterwards.
5. The CLI does not change. It already accepts a non-ASCII `--dir` with an explicit ASCII `PROJECT_NAME`. Add a CLI-level test proving this.
6. **Amendment (ADR-035, 2026-12-02):** Docker cannot build from a non-ASCII path. The skill recommends an ASCII folder name and says why in one sentence. When the user keeps a name in another script, or the path already contains one, it honours it and warns once before generating that the app will not start from that path until it is moved to or opened through an ASCII path.

### FR-68 — Plain Flow Selection Criteria and flow teaching (ADR-035)

1. Rewrite each flow's manifest `choose_when` as exactly three plain clauses, in this order:
   1. who decides the next step
   2. what the flow suits best
   3. where its work ends

   No backticks, skill ids, or field names. The manifest `description` stays as a one-line label. Starting points, to refine during implementation:
   - `mattpocock`: You start every step yourself, and nothing moves on until you say so. Best when the idea is still fuzzy and you want the agent to question you until the details are clear, then build it in one conversation. Ends when the code is built, tested, and reviewed.
   - `superpowers`: Once the plan is agreed, the agent moves through the steps on its own. Best for larger, multi-part work, which it splits into fresh helper sessions so the agent stays sharp. Ends when the work is checked and finished on its own branch.
   - `addyosmani`: The agent drives each step from a written spec. Best when the app will go live for real users, because security, speed, and monitoring checks are built into the steps. Ends at a launch checklist.
2. `references/flows.md` presents the three flows as the comparison above. It adds one closing line: if you are unsure, choose `mattpocock`. It instructs the skill to convey the comparison in the Conversation Language in its own words. The verbatim-quoting instruction is removed. Skill ids and Flow Chains move to a separate section of the file that is not read aloud.
3. `references/flows.md` gains a **How to start** block per flow: three to five English sentences naming the first thing to type and when. For `mattpocock`, for example: describe what you want, then type `/grill-with-docs`, and so on. Each block also carries the four absolute Flow Guide URLs (`docs/flows/<flow-id>/README{,.fr,.zh-CN,.zh-TW}.md`).
4. Procedure step 10 (hand-off) adds the following. Give the chosen flow's How to start in the Conversation Language. Link the Flow Guide whose language matches, and fall back to English when none matches.
5. Rewrite the introduction paragraph of every Flow Guide in all four languages in the same plain register. Do this for each flow's source (`src/dev_ready/templates/flows/<flow-id>/readme.md`) and its rendered `docs/flows/<flow-id>/README*.md` set, in one commit per flow, under the ADR-033 sync rule. Situation tables are unchanged, except for FR-69's new skills where they fit.
6. `CONTEXT.md` already carries the new Flow Selection Criteria definition (ADR-035).

### FR-69 — Catalog additions (ADR-035)

1. **Flow gap fills:**
   - Vendor `skills/engineering/prototype` from `mattpocock/skills` at the existing pin (`ed37663…`) into the `mattpocock` flow's shipped skills.
   - Vendor `skills/idea-refine` from `addyosmani/agent-skills` at the existing pin (`d2c37ef…`) into the `addyosmani` flow's shipped skills. Its `scripts/idea-refine.sh` keeps its executable bit (ADR-030).
   - Both are byte-identical under FR-16 and carry their `LICENSE` like their siblings. Neither joins the Flow Chain. Each Flow Guide may route to them where a situation fits. `prototype` fits "huge or ambiguous" and `idea-refine` fits the same row for `addyosmani`.
2. **`caveman`:**
   - Vendor `skills/caveman` from `JuliusBrussee/caveman` at a commit pinned during implementation.
   - The repository is now Apache-2.0. Also vendor its root `LICENSE` and `NOTICE` into the skill directory, and record Apache-2.0 in the manifest and `THIRD_PARTY_NOTICES.md`.
   - Its alias lines (`/caveman ultra`, `/caveman wenyan`) refer to unshipped skills. Accept this and do not edit the skill (FR-16).
3. **`i-have-adhd`:**
   - Vendor `skills/i-have-adhd` from `ayghri/i-have-adhd` (MIT) at a commit pinned during implementation, with its `LICENSE`.
4. **Offering them:**
   - Both are `--with` items in `vendor` mode with no Mount Point.
   - The interview introduces them in one message. It does not present them as a reply style to choose between. Say what each does and when it helps:
     - `caveman`: makes the agent answer briefly, useful while implementing.
     - `i-have-adhd`: makes answers structured and easy to skim, useful while learning or thinking something through.
   - Say that they do not conflict: once installed, the user switches each on when the moment calls for it. Then ask whether to install each one (yes for both, one, or neither). The recommendation is to install both.
   - If installed, the hand-off (procedure step 10) says in one or two sentences, in the Conversation Language, how to use them: type `/caveman` or `/i-have-adhd`, and say "normal mode" to stop.
5. **`graphify`:**
   - Vendor the generic-agent skill from `Graphify-Labs/graphify` (Apache-2.0) at the commit of a pinned `graphifyy` PyPI release. That skill is `graphify/skill-agents.md` → `.agents/skills/graphify/SKILL.md`, plus `graphify/skills/agents/references/` → `.agents/skills/graphify/references/`, with `LICENSE` and any `NOTICE`. Verify the commit-to-release mapping, and that this skill is the one `graphify install --project` writes for `.agents/skills/`.
   - Record the pinned `graphifyy` version in `manifest.json` (ADR-002) as an install requirement.
   - Telemetry and usage-data behaviour are not admission criteria (ADR-035).
6. **Code-map Must-Ask:** "Do you want the agent to keep a map of your code so it finds things faster as the project grows? This installs one small extra program." Recommended answer: no, for a new or small project. When chosen, the setup step (`references/setup.md`) installs the pinned version only with consent (`uv tool install graphifyy==<pinned>`). It then tells the user to build the first map once there is code (`/graphify .`).
7. Update `references/items.md`, `THIRD_PARTY_NOTICES.md` through the existing sync, and `scripts/sync_vendored.py` coverage for the three new repositories.

### Repository updates (all FRs)

- `AGENTS.md`:
  - Set the current phase to v1.2 under ADR-035 and this spec.
  - Replace the v1.1 handoff note with the same note for v1.2: Gemini implements on `"實作 v1.2"`, and Claude Code reviews on `"審查 v1.2"`.
- `docs/requirements.md`: add FR-66–FR-69. Update the catalog list and the Generation Skill description.
- `docs/roadmap.md`: add a "What v1.2 adds" section.
- `docs/architecture.md`: update the module or catalog notes, if affected.
- `README.md` plus its three translations (ADR-033, same commit):
  - The "What the skill does for you" section mentions the language question and the plain interview.
  - The "What you get" section lists the new optional items.
- `CHANGELOG.md`: a `1.2.0` entry written for users.

## Implementation Decisions

- The skill package stays within its `SKILL.md` line budget. The language rule and interview style go in `SKILL.md`, because they must not be skipped. Per-item wording, flow comparison, and How to start text go in `references/`.
- `choose_when` remains the manifest field and the single source for the comparison. `references/flows.md` keeps the same three clauses, so the repeated-flow-surface test still holds them in sync. What changes is the content and the instruction to paraphrase rather than quote.
- The Project Folder check is an agent action, not CLI behaviour. The CLI's existing exit 4 still guards collisions.
- New vendored skills follow the existing `vendored` entry shape: repository, 40-hex commit, license, and src → dest paths. `graphify` is the first vendored item that also needs an external CLI. Model the pinned `graphifyy` version as manifest data, so the skill's install command can be tested against it.
- No new Mount Points. `caveman`, `i-have-adhd`, and `graphify` are standalone skills.

## Testing Decisions

Test external behaviour at existing seams. No network in unit tests.

- **Generation Skill contract** (`test_generate_skill.py`):
  - `SKILL.md` contains the Conversation Language rule before the procedure, with the four named languages.
  - The Must-Ask list follows FR-66.4 order.
  - The interview-style rules are present.
  - The old "do not ask which language" wording is gone.
  - Step 10 names How to start, the matching-language Flow Guide, and how to use `/caveman` and `/i-have-adhd` when installed.
  - The reply-skills Must-Ask describes both skills and does not frame them as mutually exclusive.
  - The Project Folder rules are present: absolute `--dir`, explicit `PROJECT_NAME`, pre-flight write check, and never generate elsewhere.
  - Every `uv tool install graphifyy==` in the package matches the manifest pin.
- **Flow Selection Criteria** (`test_flow_selection_criteria.py`): invert the backtick rule. Every flow has exactly three clauses, and no clause contains a backtick or any shipped skill id.
- **Repeated flow surface:** `references/flows.md` still carries each manifest clause exactly. `README.md` still must not.
- **Flow Guides:** the existing four-language structure test covers the rewritten introductions. The existing "name only shipped skills" test covers `/prototype` and `/idea-refine` routes.
- **Hand-off closure (new):** for each flow, every `/skill-id` or `` `skill-id` `` hand-off named in a shipped skill's `SKILL.md` resolves to a skill shipped with that flow or to `deploy`. Keep an explicit, commented allow-list for the known non-hand-off mentions: `caveman` aliases, `writing-skills`, `using-superpowers`, `browser-testing-with-devtools`, and `context-engineering`. Adding to that list then becomes a visible decision.
- **Catalog:** `--with caveman,i-have-adhd,graphify` generates the three `.agents/skills/` directories. Without `--with`, none of them is present. Each flow's new skill is present only in that flow. The vendored drift check covers all new bytes, and the NOTICES sync covers the Apache-2.0 entries.
- **CLI:** `init demo-app --dir <tmp>/測試devReady` succeeds into a non-ASCII folder and writes `PROJECT_NAME="demo-app"`.
- Prior art: `test_generate_skill.py`, `test_readme_and_flow_guides.py`, `test_flow_selection_criteria.py`, `test_generate.py` with `project_factory.py`, and `test_sync_vendored.py`.

## Implementation order

Each step ends with `uv run pytest` and `uv run ruff check .` green. Each step is one Conventional Commit on `v1.2`, made by the implementer without asking. The implementer never pushes and never touches `main`. The reviewing session merges and pushes after review (see `AGENTS.md`).

1. **FR-69 gap fills:** vendor `prototype` and `idea-refine`, add the hand-off closure test, and update Flow Guide routes in four languages. `feat: ship prototype and idea-refine with their flows`
2. **FR-69 items:** `caveman`, `i-have-adhd`, and `graphify` as `--with` items, manifest, NOTICES, and `items.md`. `feat: restore caveman and i-have-adhd and add graphify`
3. **FR-68:** plain `choose_when`, `flows.md` comparison and How to start, and Flow Guide introductions in four languages. `feat: plain-language flow choice and flow hand-off`
4. **FR-66 + FR-67:** `SKILL.md` language rule, interview style, Must-Ask order, Project Folder rules, `project-context.md`, `setup.md` (graphify install), and the CLI non-ASCII test. `feat: plain interview with Conversation Language and Project Folder`
5. **Repository updates:** `AGENTS.md`, requirements, roadmap, architecture, READMEs in four languages, and CHANGELOG. `docs: record v1.2 in repository docs`

A hard bug means stop and report. Do not grind, and do not relax a guard to get green.

## Out of Scope

- `headroom`, `code-memory`, a GitHub MCP server, and any dev-ready-authored "talk style" skill (ADR-035).
- Translating generated files, CLI output, or `docs/`. Generated projects stay English (ADR-016).
- Detecting the host application (Claude Desktop, Antigravity, and others) in code. The write check is behavioural and works the same everywhere.
- Changing any vendored skill's content, or bumping existing pins other than adding new paths at them.
- Publishing the release. That is a separate `release` run after review.

## Further Notes

- The `caveman` repository now ships a product (an app and a CLI) beside the skill. Only the skill directory is vendored. The skill works without the CLI.
- `graphify`'s value grows with the codebase. That is why the interview recommends "no" for a new project. Update Mode cannot add an item later, so the question is asked at creation.

## Review checklist (for the reviewing session)

- [x] The first question in `SKILL.md` is the Conversation Language, and the rule binds every later message.
- [x] The interview style rules are present, and no skill id appears in the Must-Ask wording.
- [x] The Must-Asks follow FR-66.4 order (ten questions), and React quality is one question.
- [x] Project Folder: absolute `--dir`, explicit ASCII `PROJECT_NAME` mentioned once, write pre-check, and stop-and-explain with no generate-elsewhere.
- [x] `choose_when` is plain with three clauses per flow. `flows.md` paraphrases it and recommends `mattpocock` when unsure.
- [x] The hand-off gives How to start in the Conversation Language plus the matching-language Flow Guide link.
- [x] Twelve Flow Guide introductions are rewritten plainly, and their translations stay in sync.
- [x] `prototype` ships with `mattpocock` and `idea-refine` with `addyosmani`. The hand-off closure test passes.
- [x] `caveman`, `i-have-adhd`, and `graphify` are pinned, byte-identical, and attributed, with Apache-2.0 `NOTICE` handled.
- [x] The interview describes `caveman` and `i-have-adhd` and asks whether to install each one, without making the user choose between them. When they are installed, the hand-off explains how to switch them on and off.
- [x] The graphify install is consent-gated and pinned to the manifest version.
- [x] Generate one real project with `--with caveman,i-have-adhd,graphify` into a non-ASCII folder (generation succeeds), and run the Docker verification from an ASCII path (FR-67.6).
- [x] Run the skill once in a fresh agent session and read the conversation as a non-engineer would.
