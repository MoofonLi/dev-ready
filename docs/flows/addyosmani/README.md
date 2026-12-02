# Addy Osmani Flow Guide

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)

Built by Addy Osmani. The agent drives each step from a written spec; only `/deploy` always waits for you. It suits apps that will go live for real users, because security, speed, and monitoring checks are built into the steps. Its work ends at a launch checklist. To start, describe what you want, and the agent writes a short spec first and asks you to confirm it. The main steps are `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality → /shipping-and-launch`.

| Situation | Suggested skills | Why |
|---|---|---|
| Tiny change / single behaviour (requirements fully clear) | `/test-driven-development → /code-review-and-quality` | Skip upfront spec writing and task breakdown when behaviour is clear; drive the change with a failing test first and review before committing. |
| Feature that fits in one session | `/spec-driven-development → /incremental-implementation → /test-driven-development → /code-review-and-quality` | Write a concise spec before touching code, build in small working slices with TDD, and run a multi-axis quality review in the same session. |
| Feature that spans several sessions | `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality` | Persist the specification alongside `tasks/plan.md` and `tasks/todo.md` so each session can deliver and verify one slice cleanly. |
| Huge or very ambiguous goal | `/interview-me → /spec-driven-development → /planning-and-task-breakdown` | Surface hidden assumptions one question at a time with `/interview-me`, explore and narrow the idea with `/idea-refine` (and record architectural trade-offs with `/documentation-and-adrs`) before locking a spec and task breakdown. |
| Bug or performance regression | `/debugging-and-error-recovery → /test-driven-development → /code-review-and-quality` | Isolate the root cause first (pairing `/performance-optimization` when latency or queries regress), lock the fix behind a regression test, and review. |
| First deployment | `/shipping-and-launch → /deploy` (user types `/deploy`) | Run the pre-launch readiness pass (pairing `/security-and-hardening` or `/observability-and-instrumentation` as needed), then type `/deploy` yourself to configure GitHub Secrets and Variables, verify live health, and tag the release by date. |
| Every later deployment | `/shipping-and-launch → /deploy` (user types `/deploy`) | The agent never deploys unprompted; after `/shipping-and-launch` finishes, type `/deploy` to run pre-flight checks, ship, poll the health endpoint, and tag `vYYYY.MM.DD`. |
| Not sure which path to take | Ask your agent | Describe what you want to do and ask your agent which skill path fits; it reads this table in your project's `README.md`. |
