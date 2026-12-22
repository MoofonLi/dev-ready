# FR-88 – FR-91 — v1.7: Second Review, coding-tools question, motion, and IBM Bob wording

Status: **Accepted** by Moofon (2026-12-22).

Version: v1.7.0 · Branch: `v1.7` · Review base: the commit that marks this spec Accepted.

Governing decision: **[ADR-040](../../decisions/adr-040-second-review-and-motion-sources.md)**. Read it first. Use the `CONTEXT.md` terms **Second Review**, **Review Setup**, **Motion Source**, **Verify Skill**, **Verification Evidence**, **Overlay Infrastructure**, **Must-Ask**, **Enhancement**, and **Update Mode** exactly.

## Problem Statement

1. The agent that builds a feature, or a sub-agent of the same tool, is usually the only one that checks it. In `mattpocock`, fixes made after the review are not checked again.
2. The interview never learns that the user has a second coding tool that could review.
3. Users who want a lively site get style guidance but no source of good animated components, and the project's own guard would block many of them.
4. The READMEs and the interview named IBM Bob, which Moofon does not want advertised.

## User Stories

1. As a project owner with two coding tools, I want one to build and the other to review, so that one tool's blind spots do not reach my users.
2. As a project owner with one tool, I want fixes checked by a fresh reviewer, so that a fix does not quietly break something.
3. As a project owner who does not read code, I want each review finding to say what would happen to my app, so that I can decide.
4. As a user being interviewed, I want one easy question about my tools, so that I need not know what a sub-agent is.
5. As a project owner, I want to say how much the app should move, so that a shop feels lively and an admin screen stays calm.
6. As a visitor on a phone or with reduced motion turned on, I want pages to stay fast and readable.

## Implementation Decisions

### FR-88 — Second Review Skill

1. **Package.** `.agents/skills/second-review/SKILL.md`, dev-ready-authored, model- and user-invocable, in every project. No script unless a test shows prose is not enough.
2. **When.** After the flow's own review and `/verify`, once per finished piece of work (a feature, a spec, or a bug fix), not per ticket. Skip it for work that is not observable, by the same rule as the Verify Skill.
3. **Request.** The builder writes `.scratch/reviews/<slug>/request.md`: the base commit, the spec's path, what changed in two or three sentences, links to the Verification Evidence, and the tool that built it. `.scratch/reviews/` carries its own `.gitignore`, as `.scratch/evidence/` does.
4. **Two or more tools.** The builder ends by telling the user, in one sentence, to open the reviewing tool in the Project Folder and type `/second-review`. Run there without arguments, the skill picks the newest request that has no report.
5. **One tool.** If the flow's review led to fixes that were not reviewed again, a sub-agent with a fresh context reviews only those fixes. If nothing changed after the review, no Second Review runs. If the tool cannot start a sub-agent, say so and suggest a new session with `/second-review`.
6. **What the reviewer does.** It reads the request, the spec, `AGENTS.md`, and the full diff from the base commit, including untracked files. It may run read-only checks and `/verify`. It writes only `report.md` beside the request, and never edits, commits, or fixes.
7. **Report.** One verdict, **Ready** or **Fix first**, then findings. Each finding gives:
   - `file:line` and the evidence for it;
   - what would happen to the app, in everyday words;
   - importance (**must fix**, **should fix**, or **note**);
   - separately, how risky the fix is (**low**, **medium**, or **high**).

   Passing tests alone never justify **Ready**. No findings is a valid result, and the reviewer must not invent any. The report names the reviewing tool and says so when it is the same tool that built the work.
8. **After the report.** The builder checks each finding before acting on it, fixes what is right, and says why it rejects the rest. The reviewer then checks the fixes. After two rounds, open disagreements go to the user in plain words.
9. **Wiring.** One **Second Review** paragraph in the generated `AGENTS.md`, inside its 75-line budget. `guide_map.py` lists the skill, and `guide.py` reports a request that is waiting for a report as the next step. Vendored skills are not edited. `inspection` requires the new files.

### FR-89 — Coding-tools question and Review Setup

1. **New Must-Ask 5**, after "How much to steer". The agent states the tool it is running in and asks whether the user also uses another one, giving Claude, Codex, and Antigravity as the examples. If the running tool is unknown, ask which one it is.
2. **Why, in the question.** One tool can build while a different one checks the work. Never recommend buying or installing another tool; "just this one" is a complete answer.
3. **Default with two or more:** the current tool builds and the other reviews. With three, recommend one reviewer. The user may swap them.
4. **Any other tool the user names** is accepted and recorded. Say that dev-ready has not tested it when it is not a supported one.
5. **Record it** in `## Project context` as `**Review setup**: <tool> builds, <tool> reviews`, or `<tool> builds; a fresh session of the same tool reviews fixes`. Projects without the line behave as one-tool projects.
6. **Amend the existing rule** in `SKILL.md`: the answer sets up review only, and never limits which tools the project works in.
7. **Hand-off** explains the arrangement in one sentence.
8. The interview now has eight Must-Asks. Update every count in the four READMEs, `CONTEXT.md`, and `docs/requirements.md`.

### FR-90 — Motion

1. **Look question.** The existing look Must-Ask also settles movement, in the same question: **calm**, **some movement**, or **lively**. Recommend calm for internal tools and data-heavy screens, and some movement for sites that customers see. Recommend lively only when the user asks for something striking.
2. **Catalog Item `motion-ui`** (`--with motion-ui`): a dev-ready-authored skill, `mount: build`, `requires: ["frontend-design"]`. Some movement and lively select it; calm does not. The level is recorded in the **Design direction** line.
3. **Motion Sources**, installed with the shadcn CLI by namespace:

   | Source | Best for | Licence |
   |---|---|---|
   | `@motion-primitives` | small transitions and text | MIT |
   | `@cult-ui` | interactive pieces | MIT |
   | `@react-bits` | text effects and backgrounds | MIT + Commons Clause |

   The skill states that React Bits components may be used in the user's app but not sold or redistributed as components, for example in a template product.
4. **Folder.** Installed components go in `frontend/src/components/motion/`. Hand-written components never do. Before release, install one component from each source into a generated project and confirm it lands there, type-checks, and passes `biome check`. Drop any source that fails.

   **Result (2026-12-23):** Animate UI is dropped. Its files ignore the target folder, or overwrite each other when `--path` is forced, and then do not type-check. In a generated project, one component from each of the other three landed in the folder, passed `biome check` after `--write`, `tsc`, `knip`, and the guard, built with Vite, and rendered in Chrome at desktop width, phone width, and with reduced motion, without console errors. In a wider sample of 18 components, some needed small hand fixes and one failed to type-check, so the skill says to fix small problems and otherwise choose another component.
5. **Installing.** Preview with the CLI's `--dry-run`, tell the user which packages it adds, install, then read every added file.
6. **Restraint rules:**
   - use CSS or an existing component first;
   - one signature effect per screen;
   - no animated backgrounds behind forms, tables, or checkout;
   - respect reduced motion, and keep all content readable without the animation;
   - WebGL or canvas effects only at the lively level, loaded lazily, with a static fallback;
   - screenshot the screen at phone width during `/verify`.
7. **Guard.** `guard.py` skips only its `useEffect` rule under `frontend/src/components/motion/`. The checker-silencing rule and Project Guard Rules still apply.
8. **Second Review** checks that the folder holds only installed components.

### FR-91 — IBM Bob wording

1. The four root READMEs, the generated `README.md`, the interview (`SKILL.md` and the references it speaks from), and the `/guide` map do not mention IBM Bob. **Done on `main` on 2026-12-22, with a test.**
2. IBM Bob's files in generated projects, its plugin manifests, its guard support, and its mentions in the generated `AGENTS.md` and `verify` skill stay. Update Mode still refreshes `.bob/mcp.json`.
3. If a user says they use IBM Bob, record it like any other tool.

### Update Mode and documents

- Projects from before v1.7 gain `second-review` as a new skill, plus the updated `guide` and `guard.py` under the existing rules. Update Mode offers to ask the FR-89 question once and, with consent, adds the **Review setup** line. That is its only change to `## Project context`.
- Update the four READMEs, Flow Guides where they describe review, `docs/requirements.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/cli-spec.md`, and `CHANGELOG.md`.

## Testing Decisions

- **Overlay and inspection:** every flow receives `second-review`; its removal fails verification; `AGENTS.md` stays within 75 lines.
- **Skill text:** the reviewer never edits code; both verdicts, the separate importance and fix-risk scales, and the two-round limit are present; no model names appear.
- **Guide script:** a request without a report is the next step; one with a report is not.
- **Interview text:** eight Must-Asks in order; the tools question never asks for a number of agents; no IBM Bob.
- **Catalog:** `motion-ui` pulls in `frontend-design`; the skill lists exactly the three sources with their licences.
- **Guard:** `useEffect` passes in `components/motion/`, is still blocked elsewhere in `components/`, and `@ts-ignore` is still blocked in `components/motion/`.
- **Real use, once before release:** in a generated project, build a small feature with one tool, review it with another through `/second-review`, and confirm a planted bug is reported and the reviewer changed no code.

## Implementation order

1. FR-88 skill, wiring, and guide signal.
2. FR-89 question, Review Setup, and hand-off.
3. FR-90 guard exemption, then `motion-ui`, then the look question.
4. Update Mode, documents, and the translations.
5. The real-use checks. The two-tool check needs Moofon: tell him in one sentence which tool to open and what to type.

## Out of Scope

- Starting one vendor's tool from another, swarms, role definitions, and choosing models.
- Bundling third-party components, and Aceternity UI, Skillry, or Libraries.dev.
- Video recordings as Verification Evidence.
- Blocking `/deploy` on an open review.

## Review checklist

- [x] `second-review` ships in every project, changes no code when reviewing, and works with one tool and with two.
- [x] The interview asks which tools the user has, never how many agents, and records the Review Setup.
- [x] The look question settles movement, and `motion-ui` is selected only for some movement or lively.
- [x] Each Motion Source was installed for real into `components/motion/` and passed the checks.
- [x] The guard exemption covers only `useEffect` in that one folder.
- [x] No IBM Bob in the READMEs, the interview, or the `/guide` map; its project files still ship.
- [x] READMEs and translations match, and the question count is eight everywhere.
- [x] The two-tool check with a planted bug was run, and its result is recorded here.
  - **Result (2026-12-23):** Claude built a "duplicate an item" endpoint in a generated project with two planted bugs, a missing owner check and an overlong title, and a request that did not hint at them. Antigravity ran `/second-review`, answered **Fix first**, reported both as **must fix** with low fix risk, and added a fair finding about missing tests. It also listed the checks it could not run. A checksum of the tracked diff, untracked file list, `HEAD`, and spec was identical before and after, so it changed no project code; besides the report, it left only the ignored `.scratch/evidence/.gitignore`. `/guide` stopped listing the review as waiting.
