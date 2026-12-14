# Superpowers Flow Guide

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)

Built by Jesse Vincent (Obra). Once you agree on a plan, the AI works through the steps on its own; only `/deploy` always waits for you. Pick it for bigger work with many parts: the AI hands pieces to fresh helper sessions so it stays sharp. Its job is done when the work is checked and wrapped up on its own branch, a separate copy of the code. To start, describe what you want, and the AI begins by brainstorming with you. The usual order is `/brainstorming → /using-git-worktrees → /writing-plans → (/subagent-driven-development or /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`.

| Situation | Suggested skills | Why |
|---|---|---|
| Small, clear change | `/test-driven-development → /verification-before-completion` | The AI writes a failing test first, makes the smallest change that passes it, and re-runs the checks before saying it is done. |
| Feature you can finish in one conversation | `/brainstorming → /writing-plans → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | You settle the design together, the AI writes a step-by-step plan, hands each step to a fresh helper that builds it with tests, then reviews and wraps up the work. |
| Feature that needs several conversations | `/brainstorming → /using-git-worktrees → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | The AI saves the design and the plan in `docs/superpowers/` on a separate copy of the code, so a later conversation can pick up where the last one stopped. |
| Huge or still-unclear goal | `/brainstorming → /writing-plans` | This flow has no special step for huge goals, so use `/brainstorming` to narrow the idea down to one clear piece at a time, then plan that piece. |
| Something is broken or slow | `/systematic-debugging → /test-driven-development → /verification-before-completion` | The AI traces the real cause step by step before fixing anything, captures the bug in a failing test, and confirms that every test passes. |
| Going live for the first time | `/finishing-a-development-branch → /deploy` (user types `/deploy`) | After the AI wraps up the work, you type `/deploy` yourself. It fills in the settings your server needs on GitHub, runs checks before the release, confirms the live site responds, and tags the release with the date. |
| Every later release | `/finishing-a-development-branch → /deploy` (user types `/deploy`) | The AI never releases on its own. When `/finishing-a-development-branch` is done, type `/deploy`: it runs the checks, releases, confirms the live site responds, and tags it `vYYYY.MM.DD`. |
| Not sure where to start | Ask your agent | Describe what you want to do and ask which path fits; it reads this table in your project's `README.md`. |
