---
name: guide
description: Show what this project can do and where the work stands - its Engineering Flow, every skill and how it runs, the extras chosen at setup, and the single next step. Use when the user asks what they can do, which skills exist, where they are, or what to do next, and whenever the user runs /guide.
---

# Guide

Give the user a short, accurate map of their project and one next step. The owner may not read code: plain words, no file dumps.

## 1. Run the script

From the project root:

```bash
python3 .agents/skills/guide/scripts/guide.py
```

It merges the project map written at setup (`.agents/skills/guide/project-map.json`) with the live project: what the app does, the skills present and how each runs, the Browser Tool configuration, whether the app answers on port 8000, the specs, tickets, and plans the Engineering Flow has written, and the Git history. It changes nothing.

## 2. Tell the user

When the script reports a Second Review waiting for its report, that review is the next step.

1. Translate the result into the Conversation Language recorded under `## Project context` in `AGENTS.md` (otherwise the language the user writes in). Keep commands and skill names exactly as printed.
2. When the result has a part "What the app does", say it in one or two lines. When the user asks what the app can do, run the command named there and give the whole list, one line for each feature.
3. Say which Engineering Flow the project uses and mark where the work stands in its Flow Chain, using the progress signals: specs, tickets, and plans written, commits, and whether the app is running. A response on port 8000 alone cannot identify which project is running. If uncertain, report only that the port answered.
4. Distinguish built-in tools from active protections. Repeat any host limitations the guide reports and mention the extras chosen at setup. List every skill only when the user asks for it.
5. End with **the single next step**: one command, or one sentence the user can act on now (for example "ask me to start the app", or the next Flow Chain step exactly as the script prints it).

If the script reports that the project map is missing, say so and suggest updating the project with dev-ready; still give the rest.
