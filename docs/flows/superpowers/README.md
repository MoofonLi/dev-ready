# Superpowers Flow Guide

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)

Built by Jesse Vincent (Obra). Once you agree on a plan, the AI works through it on its own; only `/deploy` waits for you. Good for big jobs with many parts: the AI hands pieces to fresh helper sessions so it stays sharp. It is done when the work is checked and wrapped up on its own branch (a separate copy of the code). To start, just describe what you want; the AI begins by brainstorming with you. Usual order: `/brainstorming → /using-git-worktrees → /writing-plans → (/subagent-driven-development or /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`.

| Situation | Suggested skills | Why |
|---|---|---|
| Small, clear change | `/test-driven-development → /verification-before-completion` | The AI writes a failing test, makes the smallest change that passes, and reruns the checks before calling it done. |
| Feature you can finish in one conversation | `/brainstorming → /writing-plans → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | You settle the design together. The AI writes a step-by-step plan, hands each step to a fresh helper that builds it with tests, then reviews and wraps up. |
| Feature that needs several conversations | `/brainstorming → /using-git-worktrees → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | The AI saves the design and plan in `docs/superpowers/` on a separate copy of the code, so the next conversation picks up where this one stopped. |
| Huge or still-unclear goal | `/brainstorming → /writing-plans` | This flow has no special step for huge goals. Use `/brainstorming` to narrow it to one clear piece, then plan that piece. |
| Something is broken or slow | `/systematic-debugging → /test-driven-development → /verification-before-completion` | The AI traces the real cause before fixing anything, captures the bug in a failing test, and confirms every test passes. |
| Going live for the first time | `/finishing-a-development-branch → /deploy` (user types `/deploy`) | After the AI wraps up, you type `/deploy`. It fills in your server's settings on GitHub, runs pre-release checks, confirms the live site responds, and tags the release with the date. |
| Every later release | `/finishing-a-development-branch → /deploy` (user types `/deploy`) | The AI never releases on its own. After `/finishing-a-development-branch`, type `/deploy`: it runs the checks, releases, confirms the live site responds, and tags it `vYYYY.MM.DD`. |
| Not sure where to start | Ask your agent | Say what you want to do and ask which path fits. It reads this table in your project's `README.md`. |

Whatever the situation, before the AI calls a visible change done it runs `/verify`: it checks the running app at `http://localhost:8000`, saves screenshots of the changed screens to `.scratch/evidence/`, checks that no password or key was left in the code, and tells you which checks passed, which failed, and which it had to skip and why. You can also type `/verify` yourself at any time. If the app is not running, ask the AI to start it. Type `/guide` any time to see where your work stands in this flow and what to do next.
