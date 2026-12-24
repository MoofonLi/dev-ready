# Coffee-shop benchmark

One brief, one AI model, two websites: one started with dev-ready, one without it. An independent checker from another company then tests both sites without being told which is which.

**Status: trial round, one site per side.** One run per side can show what happened, not how often it happens, so this page never turns the result into a percentage or an average. The brief, prompts, and checklist were committed before any site was built. **Results: [round 1](results/round-1/README.md).**

## What is the same on both sides

- The [brief](brief.md), the [build and check prompts](prompts/), and the [rules](prompts/rules.md).
- The model (`claude-sonnet-5-6` in Claude Code), three sessions (setup, build, check), and the time and cost limits in [`run_arm.py`](harness/run_arm.py).
- A clean session: no personal settings, memory, or plugins, and no human help.

## What is different

- **With dev-ready**: the setup session may use the dev-ready v1.7.0 skill, with the interview answers written in [`setup-with.md`](prompts/setup-with.md). Later sessions open the generated project, including its skills, guard, and browser tool.
- **Without dev-ready**: the setup session chooses its own technology and structure.

Other projects were running on the test computer, so a script moved the generated project's host ports, image name, and proxy labels ([`relocate_ports.py`](harness/relocate_ports.py)). Nothing else was edited by hand.

## How it is scored

Ten pass-or-fail items plus a separate look comparison, all in the [checklist](checklist.md). The checks do not use dev-ready's own `/verify`.
