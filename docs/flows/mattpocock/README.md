# Matt Pocock Flow Guide

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)

Built from Matt Pocock's engineering skills. You start every step, and nothing moves on until you say so. Good when your idea is still fuzzy: the AI keeps asking until the details are clear, then builds it. It is done once the code is written, tested, and checked. To start, describe what you want and type `/grill-with-docs`. Usual order: `/grill-with-docs → /to-spec → /to-tickets → /implement or /implement-spec → /improve-codebase-architecture`.

| Situation | Suggested skills | Why |
|---|---|---|
| Small, clear change | `/tdd → /code-review` | You know what to change, so skip the questions. The AI writes a failing test, makes it pass, then reviews its change. For a tidy-up that changes no behaviour, just use `/implement`. |
| Feature you can finish in one conversation | `/grill-with-docs → /implement` | The AI asks until the tricky cases are clear, then builds it with tests and checks it, all in one go. |
| Feature that needs several conversations | `/grill-with-docs → /to-spec → /to-tickets → /implement or /implement-spec` | The AI writes the plan and splits it into small tasks. Each new conversation takes one task with `/implement`, so you can stop at any point. Or type `/implement-spec` once: the AI builds the tasks that don't depend on each other at the same time, each in its own copy of the code, and joins them on one branch. Before you close a conversation, `/handoff` writes a short note so the next one picks up where you left off. If the code starts to feel tangled, run `/improve-codebase-architecture`. |
| Huge or still-unclear goal | `/wayfinder → /to-spec → /to-tickets → /implement` | The AI maps out the problem with you first. It uses `/research` for questions about outside services, and a throwaway `/prototype` when you need to see how something looks or works. Then it writes the plan and the tasks. |
| Something is broken or slow | `/diagnosing-bugs → /tdd → /code-review` | The AI finds the real cause, with evidence, before changing any code, adds a test so the bug can't come back, then checks the fix. |
| Going live for the first time | `/deploy` | You type it yourself. The AI checks your GitHub setup, fills in your server's settings, runs pre-release checks, confirms the live site responds, and tags the release with the date. If a step needs you in an outside dashboard (an API key, a sign-in app, a domain name), type `/wizard` and the AI writes a script that walks you through it click by click and saves the values for you. |
| Every later release | `/deploy` | The AI reruns the tests and checks, releases, confirms the live site responds, and tags it `vYYYY.MM.DD`. If something fails, it tells you how to roll back. |
| Not sure where to start | Ask your agent | Say what you want to do and ask where to start. It reads this table in your project's `README.md`. |

Whatever the situation, before the AI calls a visible change done, whether it built it with `/implement` or `/implement-spec`, it runs `/verify`: it checks the running app at `http://localhost:8000`, saves screenshots of the changed screens to `.scratch/evidence/`, and tells you which checks passed, which failed, and which it had to skip and why. You can also type `/verify` yourself at any time.
