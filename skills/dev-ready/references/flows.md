# Engineering Flows (`--flow`)

Every generated project includes one Engineering Flow (`mattpocock` by default). The flow decides how the user and the agent work together after generation.

How to use this file:

- **Comparison** is what the user hears when choosing. Convey it in the Conversation Language, in your own words. Refer to each flow by its title, and explain any technical word you keep (such as a branch or a spec) in everyday words. Never say a skill id, flag, or the field names behind it.
- **How to start** is what the user hears at hand-off (procedure step 11), for the chosen flow only. Its **First prompt** line is what the Session Launch types into the new session, written in the Conversation Language.
- **Reference** is for you. Do not read it aloud.

## Comparison

For each flow: who decides the next step, what it suits best, and where its work ends.

### Matt Pocock's skills (`mattpocock`, default)

- You begin every step yourself, and nothing moves on until you say so.
- Best when the idea is still fuzzy and you want the agent to question you until the details are clear, then build in one session or across parallel tasks.
- Ends when the code is built, tested, and reviewed.

### Superpowers (`superpowers`)

- Once the plan is agreed, the agent moves through the steps on its own.
- Best for larger, multi-part work, which it splits across fresh helper sessions so the agent stays sharp.
- Ends when the work is checked and finished on its own branch.

### Addy Osmani's Agent Skills (`addyosmani`)

- The agent drives each step from a written spec.
- Best when the app will go live for real users, because security, speed, and monitoring checks are built into the steps.
- Ends at a launch checklist.

### Lauren Tan's pstack (`pstack`)

- You start with one command, and the agent picks the matching checklist for the task and runs it.
- Best when you know what you want and care about simple, proven code.
- Ends when the result is shown working and ready for your review.

Before selection, explain the trade-off. Cursor supports the most pstack features, but dev-ready does not wire up its live guard hooks or browser tool there. Other tools may lack Cursor automations, parallel helpers or per-task model selection. The agent names any steps it skips. It can use more of the user's AI plan, because it may ask several helpers at once.

If you are unsure, choose `mattpocock`.

## How to start

Give the chosen flow's block in the Conversation Language, then link the Flow Guide whose language matches. When none matches, link the English one.

### `mattpocock`

Describe what you want to build or change in plain words, then type `/grill-with-docs`, and the agent questions you until the details are clear. For work that fits one session, type `/implement` next. For bigger work, type `/to-spec` and then `/to-tickets`; then either run `/implement` once per ticket, or type `/implement-spec` once and the agent builds the tickets that do not depend on each other in parallel. For a bug, start with `/diagnosing-bugs` instead. Type `/handoff` before switching to a new session or another coding tool, and `/wizard` when a setup step needs you in an outside dashboard.

- **First prompt:** `/grill-with-docs` followed by the user's own description of what they are building.
- English: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md>
- Français: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md>
- 简体中文: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md>
- 繁體中文: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md>

### `superpowers`

Describe what you want to build or change in plain words, and the agent starts brainstorming with you on its own; if it does not, type `/brainstorming`. Answer its questions, and approve the design and the written plan when they look right. With the plan it asks how to build: "Native" (it builds everything itself, cheapest and fastest) or "Subagent-driven" (fresh helper sessions build and check the steps, most thorough, if the coding tool supports them). After that, it works on a separate branch and checks the result before it reports back. You step in when it asks for a decision.

- **First prompt:** the user's own description of what they are building.
- English: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md>
- Français: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md>
- 简体中文: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md>
- 繁體中文: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md>

### `addyosmani`

Describe what you want to build or change in plain words, and the agent writes a short spec first and asks you to confirm it. If the idea is still rough, type `/interview-me` or `/idea-refine` before that. Once you approve the spec, the agent plans small tasks and builds and tests them one at a time. When the app is ready for real users, it walks you through a launch checklist, and you type `/deploy` to go live.

- **First prompt:** the user's own description of what they are building.
- English: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md>
- Français: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md>
- 简体中文: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md>
- 繁體中文: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md>

### `pstack`

Type `/poteto-mode`, then describe what you want to build or change in plain words, and the agent picks the matching checklist and follows it. When you are not sure which command fits, ask `/poteto-help`. If you doubt a design, type `/interrogate`, and several reviewers try to break it. The agent shows you the working result and asks before it publishes anything, sends your code to another company, or starts paid work. When the app is ready for real users, type `/deploy` to go live.

- **First prompt:** `/poteto-mode` followed by the user's own description of what they are building.
- English: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.md>
- Français: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.fr.md>
- 简体中文: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.zh-CN.md>
- 繁體中文: <https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.zh-TW.md>

## Reference

Skill ids and Flow Chains, for your own use. Do not read this section aloud.

Recommendation rules for Must-Ask 4, applied to the answer to question 2; the first match wins:

1. The idea is still fuzzy, or this is the user's first project → `mattpocock`.
2. Real customers, payments, or going live soon → `addyosmani`.
3. Large multi-part work the user wants the agent to drive → `superpowers`.
4. The user knows exactly what they want and asks to see every change proven, or already works in Cursor → `pstack`.
5. Otherwise → `mattpocock`.

Give the reason in one everyday sentence, by the flow's title. A flow the user names is always the answer, whatever these rules say.


- `mattpocock` (user-invoked) — A user-driven Engineering Flow that builds in one working session or across parallel worktrees. Chain: `grill-with-docs` → `to-spec` → `to-tickets` → (`implement` or `implement-spec`) → `improve-codebase-architecture`. Also ships `grilling`, `domain-modeling`, `tdd`, `diagnosing-bugs`, `code-review`, `codebase-design`, `setup-matt-pocock-skills`, `wayfinder`, `research`, `prototype`, `wait-what`, `wizard`, and `handoff`.
- `superpowers` (model-invoked) — A model-driven Engineering Flow whose implementation can fan out across fresh subagents. Chain: `brainstorming` → `writing-plans` → `using-git-worktrees` → (`subagent-driven-development` or `executing-plans`) → `test-driven-development` → `requesting-code-review` → `finishing-a-development-branch`.
- `addyosmani` (model-invoked) — A model-driven Engineering Flow spanning specification, implementation, production readiness, and shipping. Chain: `spec-driven-development` → `planning-and-task-breakdown` → `incremental-implementation` → `test-driven-development` → `code-review-and-quality` → `shipping-and-launch`. Also ships `interview-me`, `idea-refine`, and specialist skills for security, performance, and observability.
- `pstack` (user-invoked) — A router-driven Engineering Flow whose single command picks a playbook for each task and asks for proof that the result works. Chain: `poteto-mode`, a router that picks one of 22 playbooks (such as feature, bug fix, performance, investigation, refactoring, and multi-phase plan) and runs the skills it names. Ships all 60 upstream skills, among them `poteto-help`, `architect`, `interrogate`, `how`, `why`, `tdd`, `blast-radius`, `figure-it-out`, `bro`, `ketchup`, and 24 `principle-*` skills. Its helper definitions, guides, and dormant automations sit beside the skills in `.agents/`.
