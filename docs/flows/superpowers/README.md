# Superpowers Flow Guide

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)

Built by Jesse Vincent (Obra). Once you agree on a plan, the agent moves through the steps on its own; only `/deploy` always waits for you. It suits larger, multi-part work, which it splits across fresh helper sessions so the agent stays sharp. Its work ends when the result is checked and finished on its own branch. To start, describe what you want, and the agent begins by brainstorming with you. The main steps are `/brainstorming → /using-git-worktrees → /writing-plans → (/subagent-driven-development or /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`.

| Situation | Suggested skills | Why |
|---|---|---|
| Tiny change / single behaviour (requirements fully clear) | `/test-driven-development → /verification-before-completion` | Write the failing test first, make the minimal passing change, and run fresh verification commands before claiming the task is complete. |
| Feature that fits in one session | `/brainstorming → /writing-plans → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | Settle the design, write a concrete implementation plan, fan independent tasks across fresh subagents in the current session with TDD, review, and finish the branch. |
| Feature that spans several sessions | `/brainstorming → /using-git-worktrees → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | Save the design and plan under `docs/superpowers/` inside an isolated Git worktree so later sessions can resume `/executing-plans` across review checkpoints. |
| Huge or very ambiguous goal | `/brainstorming → /writing-plans` | Superpowers has no dedicated discovery skill for huge goals; `/brainstorming` is the closest step — use it to narrow scope into one focused design document at a time before planning. |
| Bug or performance regression | `/systematic-debugging → /test-driven-development → /verification-before-completion` | Trace the root cause systematically before proposing fixes, reproduce it with a failing test, and verify the full suite passes. |
| First deployment | `/finishing-a-development-branch → /deploy` (user types `/deploy`) | After the agent finishes and integrates the branch, type `/deploy` yourself to configure production GitHub Secrets and Variables, run pre-flight checks, poll live health, and tag the release by date. |
| Every later deployment | `/finishing-a-development-branch → /deploy` (user types `/deploy`) | The agent never deploys on its own; once `/finishing-a-development-branch` completes, type `/deploy` to run pre-flight checks, ship, verify the health endpoint, and tag `vYYYY.MM.DD`. |
| Not sure which path to take | Ask your agent | Describe what you want to do and ask your agent which path applies; it reads this table in your project's `README.md`. |
