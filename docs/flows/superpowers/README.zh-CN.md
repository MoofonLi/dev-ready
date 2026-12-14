# Superpowers 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)

本流程由 Jesse Vincent（Obra）打造。你们一起定好计划后，AI 会自己一步步做下去；只有 `/deploy` 一定会等你。适合有很多部分的大型工作：AI 会把工作分给全新的助手会话，让自己保持清醒。工作在它自己的分支（一份独立的代码副本）上检查完、收尾后就结束。开始时，说出你想做什么，AI 会先和你一起发想。一般顺序是 `/brainstorming → /using-git-worktrees → /writing-plans → (/subagent-driven-development or /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 小而明确的修改 | `/test-driven-development → /verification-before-completion` | AI 先写一个会失败的测试，做出能让它通过的最小修改，并在说完成之前重新跑一遍检查。 |
| 一次对话就能完成的功能 | `/brainstorming → /writing-plans → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | 你们一起定好设计，AI 写出一步步的计划，把每一步交给一个全新的助手边写测试边完成，最后审查并收尾。 |
| 需要好几次对话的功能 | `/brainstorming → /using-git-worktrees → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | AI 把设计和计划存在一份独立代码副本里的 `docs/superpowers/`，下一次对话就能从上次停下的地方接着做。 |
| 很大或还不清楚的目标 | `/brainstorming → /writing-plans` | 这个流程没有专门处理超大目标的步骤，所以用 `/brainstorming` 把想法一次缩小成一个清楚的部分，再为那个部分做计划。 |
| 有东西坏了或变慢 | `/systematic-debugging → /test-driven-development → /verification-before-completion` | AI 先一步步追查出真正的原因再动手修，用一个会失败的测试重现这个 bug，并确认所有测试都通过。 |
| 第一次上线 | `/finishing-a-development-branch → /deploy` （由你输入 `/deploy`） | AI 收尾完成后，由你自己输入 `/deploy`。它会在 GitHub 上填好服务器需要的设定，上线前先跑检查，确认线上网站有回应，并用日期标记这个版本。 |
| 之后每次上线 | `/finishing-a-development-branch → /deploy` （由你输入 `/deploy`） | AI 绝不会自己上线。`/finishing-a-development-branch` 完成后，输入 `/deploy`：它会跑检查、发布、确认线上网站有回应，并标记为 `vYYYY.MM.DD`。 |
| 不知道从哪里开始 | 直接询问 AI | 说出你想做的事，问它适合走哪条路；它会读取你项目 `README.md` 里的这张表。 |
