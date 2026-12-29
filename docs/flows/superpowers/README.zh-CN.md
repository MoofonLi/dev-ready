# Superpowers 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)

这套流程由 Jesse Vincent（Obra）打造。计划一谈好，AI 就自己一路做下去，只有 `/deploy` 一定会等你。适合零件很多的大工程：AI 可以把工作分给一个个全新的助手会话，让自己保持清醒。工作在独立分支（Git 里另开的一条工作线）上检查完、收好尾，就算完成。开始时，说出你想做什么就好，AI 会先和你一起头脑风暴。一般顺序是 `/brainstorming → /writing-plans → /using-git-worktrees → (/subagent-driven-development or /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 小而明确的修改 | `/test-driven-development → /verification-before-completion` | AI 先写一个会失败的测试，用最小的改动让它通过，说“好了”之前会再跑一次检查。 |
| 一次对话就能完成的功能 | `/brainstorming → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | 你们先一起定好设计，AI 再写出分步计划。它问你要怎么做的时候，选最省、最快的“Native”：AI 自己边写测试边做完每一步，最后整体检查一次（你的 AI 工具有助手功能的话，会交给一个全新的助手），然后收尾。 |
| 需要好几次对话的功能 | `/brainstorming → /writing-plans → /using-git-worktrees → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | AI 把设计和计划存在 `docs/superpowers/`。如果你的 AI 工具能启动助手，就选最仔细的“Subagent-driven”：每一步（或一组小步骤）由全新的助手来做，再由别的助手检查。AI 会记下做完的每一步，你同意的话就放在代码的另一份副本里，下次开新对话就能从那里接着做。 |
| 很大或还不清楚的目标 | `/brainstorming → /writing-plans` | 这套流程没有专门处理大目标的步骤。先用 `/brainstorming` 把想法缩小成一块清楚的部分，再给那一块做计划。 |
| 有东西坏了或变慢 | `/systematic-debugging → /test-driven-development → /verification-before-completion` | AI 一步步追出真正的原因才动手修，用一个会失败的测试把 bug 抓住，最后确认所有测试都通过。 |
| 第一次上线 | `/finishing-a-development-branch → /deploy` （由你输入 `/deploy`） | AI 收好尾之后，由你自己输入 `/deploy`。它会在 GitHub 上填好服务器要的设置、上线前跑一轮检查、确认网站有响应，再用日期标记这个版本。 |
| 之后每次上线 | `/finishing-a-development-branch → /deploy` （由你输入 `/deploy`） | AI 绝不会自己上线。`/finishing-a-development-branch` 做完后，输入 `/deploy`：它会跑检查、发布、确认网站有响应，并标上 `vYYYY.MM.DD`。 |
| 不知道从哪里开始 | 直接询问 AI | 说出你想做的事，问它哪条路合适。它会去看你项目 `README.md` 里的这张表。 |

不管是哪种情况，AI 在说一个看得见的改动完成之前，都会先运行 `/verify`：它会检查在 `http://localhost:8000` 运行中的应用，把改动过的页面截图存到 `.scratch/evidence/`，确认代码里没有留下密码或密钥，再告诉你哪些检查通过了、哪些失败了，以及哪些不得不跳过、为什么。你也可以随时自己输入 `/verify`。应用没在运行时，请 AI 帮你启动。随时输入 `/guide`，就能看到你在这个流程里做到哪里、下一步做什么。如果你用两个 AI 编程工具，做完一项工作后打开另一个，输入 `/second-review`：它会检查成果并告诉你发现了什么，但不会改任何东西。
