# Matt Pocock Flow Guide

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)

Built from Matt Pocock's engineering skills. You start every step yourself, and nothing moves on until you say so. Pick it when your idea is still fuzzy: the AI keeps asking you questions until the details are clear, then builds it. Its job is done when the code is written, tested, and checked. To start, describe what you want and type `/grill-with-docs`. The usual order is `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`.

| Situation | Suggested skills | Why |
|---|---|---|
| Small, clear change | `/tdd → /code-review` | You already know exactly what should change, so skip the questions. The AI writes a test that fails first, makes it pass, then checks its own change. For a tidy-up that changes no behaviour, just run `/implement`. |
| Feature you can finish in one conversation | `/grill-with-docs → /implement` | The AI asks questions until the tricky cases are clear, then builds it with tests and checks the result, all in one conversation. |
| Feature that needs several conversations | `/grill-with-docs → /to-spec → /to-tickets → /implement` | The AI writes the plan down and splits it into small tasks, so each new conversation picks up one task with `/implement` and you can stop at any point. When the code starts to feel tangled, run `/improve-codebase-architecture`. |
| Huge or still-unclear goal | `/wayfinder → /to-spec → /to-tickets → /implement` | The AI first maps out the problem with you. It sends questions about outside services to `/research`, and builds a quick throwaway `/prototype` when you need to see how something should look or behave. Then it writes the plan and the tasks. |
| Something is broken or slow | `/diagnosing-bugs → /tdd → /code-review` | The AI finds the real cause, with evidence, before touching any code, adds a test so the bug cannot come back, then checks the fix. |
| Going live for the first time | `/deploy` | You type it yourself. The AI checks your GitHub setup, fills in the settings your server needs, runs checks before the release, confirms the live site responds, and tags the release with the date. |
| Every later release | `/deploy` | The AI re-runs the tests and checks, releases the new version, confirms the live site responds, and tags it `vYYYY.MM.DD`. If something fails, it tells you how to roll back. |
| Not sure where to start | Ask your agent | Describe what you want to do and ask which skill to start with; it reads this table in your project's `README.md`. |
