# Matt Pocock Flow Guide

**English** | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)

Built from Matt Pocock's engineering skills. You start every step yourself, and nothing moves on until you say so. It suits work where the idea is still fuzzy: the agent questions you until the details are clear, then builds it in one conversation. Its work ends when the code is built, tested, and reviewed. To start, describe what you want and type `/grill-with-docs`. The main steps are `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`.

| Situation | Suggested skills | Why |
|---|---|---|
| Tiny change / single behaviour (requirements fully clear) | `/tdd → /code-review` | Skip interrogation and spec writing when the behaviour is already settled; write the failing test first, pass it, and review the diff (or run `/implement` directly for a non-behavioural cleanup). |
| Feature that fits in one session | `/grill-with-docs → /implement` | Stress-test edge cases, domain terms, and architectural trade-offs in conversation, then build test-first and run the two-axis review without ticket overhead. |
| Feature that spans several sessions | `/grill-with-docs → /to-spec → /to-tickets → /implement` | Record a durable spec and tracer-bullet tickets so each session can run `/implement` on one ready ticket and stop cleanly at any checkpoint (follow with `/improve-codebase-architecture` when module boundaries need deepening). |
| Huge or very ambiguous goal | `/wayfinder → /to-spec → /to-tickets → /implement` | Chart the problem space, send questions about outside docs and APIs to `/research`, and resolve open architectural forks (build a throwaway `/prototype` when how it should look or behave is the open question) before locking a spec and tickets into the main chain. |
| Bug or performance regression | `/diagnosing-bugs → /tdd → /code-review` | Isolate the root cause with concrete evidence before touching code, lock the fix behind a regression test, and review the change. |
| First deployment | `/deploy` | User-invoked setup: verifies `gh` and your GitHub remote, configures production Secrets and Variables for your Deployment Route, runs pre-flight checks, polls the live health check, and tags the release by date. |
| Every later deployment | `/deploy` | Re-runs tests, lint, CI, and migration checks, ships the build, verifies the production health endpoint, and tags `vYYYY.MM.DD` (or shares rollback steps on failure). |
| Not sure which path to take | Ask your agent | Describe what you want to do and ask your agent which skill to start with; it reads this table in your project's `README.md`. |
