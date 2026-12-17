# Addy Osmani Flow Guide

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)

Built by Addy Osmani. The AI leads each step from a short written spec; only `/deploy` waits for you. Good for apps real users depend on: security, speed, and monitoring checks are built into the steps. It is done when the launch checklist is complete. To start, describe what you want; the AI writes a short spec and asks you to confirm it. Usual order: `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality → /shipping-and-launch`.

| Situation | Suggested skills | Why |
|---|---|---|
| Small, clear change | `/test-driven-development → /code-review-and-quality` | You know what to change, so skip the spec. The AI writes a failing test, makes it pass, and checks the change before saving it. |
| Feature you can finish in one conversation | `/spec-driven-development → /incremental-implementation → /test-driven-development → /code-review-and-quality` | The AI writes a short spec, builds in small pieces that each work on their own, and checks quality, all in one conversation. |
| Feature that needs several conversations | `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality` | The AI saves the spec with a plan (`tasks/plan.md`) and a to-do list (`tasks/todo.md`), so each conversation finishes and checks one piece. |
| Huge or still-unclear goal | `/interview-me → /spec-driven-development → /planning-and-task-breakdown` | The AI asks one question at a time to find what you haven't said yet, sharpens the idea with `/idea-refine`, and records big design choices with `/documentation-and-adrs`. Then it writes the spec and the tasks. |
| Something is broken or slow | `/debugging-and-error-recovery → /test-driven-development → /code-review-and-quality` | The AI finds the real cause first (with `/performance-optimization` if things got slow), adds a test so the bug can't come back, and checks the fix. |
| Going live for the first time | `/shipping-and-launch → /deploy` (user types `/deploy`) | The AI runs the pre-launch checks, adding `/security-and-hardening` or `/observability-and-instrumentation` when needed. Then you type `/deploy`: it fills in your GitHub settings, confirms the live site responds, and tags the release with the date. |
| Every later release | `/shipping-and-launch → /deploy` (user types `/deploy`) | The AI never releases on its own. After `/shipping-and-launch`, type `/deploy`: it runs the checks, releases, confirms the live site responds, and tags it `vYYYY.MM.DD`. |
| Not sure where to start | Ask your agent | Say what you want to do and ask which path fits. It reads this table in your project's `README.md`. |

Whatever the situation, before the AI calls a visible change done it runs `/verify`: it checks the running app at `http://localhost:8000`, saves screenshots of the changed screens to `.scratch/evidence/`, checks that no password or key was left in the code, and tells you which checks passed, which failed, and which it had to skip and why. You can also type `/verify` yourself at any time. If the app is not running, ask the AI to start it. Type `/guide` any time to see where your work stands in this flow and what to do next.
