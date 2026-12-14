# Addy Osmani 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)

本流程由 Addy Osmani 打造。AI 依照一份简短的书面规格带领每一步；只有 `/deploy` 一定会等你。适合会有真实用户使用的应用：安全、速度和监控的检查都包含在步骤里。上线检查清单完成时，它的工作就结束了。开始时，说出你想做什么，AI 会先写一份简短规格请你确认。一般顺序是 `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality → /shipping-and-launch`。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 小而明确的修改 | `/test-driven-development → /code-review-and-quality` | 你已经知道要改什么，就不用写规格。AI 先写一个会失败的测试，再让它通过，保存前先检查修改。 |
| 一次对话就能完成的功能 | `/spec-driven-development → /incremental-implementation → /test-driven-development → /code-review-and-quality` | AI 动手写代码前先写一份简短规格，把功能拆成一小块一小块、每块都能单独运作，并在同一次对话里检查质量。 |
| 需要好几次对话的功能 | `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality` | AI 把规格连同计划（`tasks/plan.md`）和待办清单（`tasks/todo.md`）一起保存，每次对话完成并检查其中一块。 |
| 很大或还不清楚的目标 | `/interview-me → /spec-driven-development → /planning-and-task-breakdown` | AI 一次问你一个问题，找出你还没说出口的想法，用 `/idea-refine` 把想法磨清楚，并用 `/documentation-and-adrs` 记下重大的设计决定，之后才写规格和任务。 |
| 有东西坏了或变慢 | `/debugging-and-error-recovery → /test-driven-development → /code-review-and-quality` | AI 先找出真正的原因（变慢时会加上 `/performance-optimization`），加上测试让这个 bug 不会再出现，并检查修复结果。 |
| 第一次上线 | `/shipping-and-launch → /deploy` （由你输入 `/deploy`） | AI 先跑上线前检查，需要时加上 `/security-and-hardening` 或 `/observability-and-instrumentation`。然后由你自己输入 `/deploy`：它会填好你的 GitHub 设定，确认线上网站有回应，并用日期标记这个版本。 |
| 之后每次上线 | `/shipping-and-launch → /deploy` （由你输入 `/deploy`） | AI 绝不会自己上线。`/shipping-and-launch` 完成后，输入 `/deploy`：它会跑检查、发布、确认线上网站有回应，并标记为 `vYYYY.MM.DD`。 |
| 不知道从哪里开始 | 直接询问 AI | 说出你想做的事，问它适合走哪条路；它会读取你项目 `README.md` 里的这张表。 |
