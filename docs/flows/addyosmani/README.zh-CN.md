# Addy Osmani 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)

这套流程由 Addy Osmani 打造。AI 照着一份简短的书面规格带你走每一步，只有 `/deploy` 一定会等你。适合真的会有人在用的应用：安全、速度和监控的检查都内置在步骤里。上线检查清单全部打勾，就算完成。开始时，说出你想做什么，AI 会先写一份简短规格请你确认。一般顺序是 `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality → /shipping-and-launch`。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 小而明确的修改 | `/test-driven-development → /code-review-and-quality` | 你已经知道要改什么，就跳过规格。AI 先写一个会失败的测试，让它通过，保存前再检查一次。 |
| 一次对话就能完成的功能 | `/spec-driven-development → /incremental-implementation → /test-driven-development → /code-review-and-quality` | AI 动手前先写一份简短规格，再一小块一小块做，每块都能单独运行，同一次对话里就把质量检查完。 |
| 需要好几次对话的功能 | `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality` | AI 把规格连同计划（`tasks/plan.md`）和待办清单（`tasks/todo.md`）存起来，每次对话完成并检查一块。 |
| 很大或还不清楚的目标 | `/interview-me → /spec-driven-development → /planning-and-task-breakdown` | AI 一次问你一个问题，把你还没说到的事挖出来，用 `/idea-refine` 把想法打磨清楚，用 `/documentation-and-adrs` 记下重大的设计决定，之后才写规格和任务。 |
| 有东西坏了或变慢 | `/debugging-and-error-recovery → /test-driven-development → /code-review-and-quality` | AI 先找到真正的原因（变慢的话会加上 `/performance-optimization`），补一个测试让 bug 不会再出现，最后检查修好了没有。 |
| 第一次上线 | `/shipping-and-launch → /deploy` （由你输入 `/deploy`） | AI 先跑上线前的检查，需要时加上 `/security-and-hardening` 或 `/observability-and-instrumentation`。接着由你自己输入 `/deploy`：它会填好 GitHub 设置、确认网站有响应，再用日期标记这个版本。 |
| 之后每次上线 | `/shipping-and-launch → /deploy` （由你输入 `/deploy`） | AI 绝不会自己上线。`/shipping-and-launch` 做完后，输入 `/deploy`：它会跑检查、发布、确认网站有响应，并标上 `vYYYY.MM.DD`。 |
| 不知道从哪里开始 | 直接询问 AI | 说出你想做的事，问它哪条路合适。它会去看你项目 `README.md` 里的这张表。 |

不管是哪种情况，AI 在说一个看得见的改动完成之前，都会先运行 `/verify`：它会检查在 `http://localhost:8000` 运行中的应用，把改动过的页面截图存到 `.scratch/evidence/`，确认代码里没有留下密码或密钥，再告诉你哪些检查通过了、哪些失败了，以及哪些不得不跳过、为什么。你也可以随时自己输入 `/verify`。应用没在运行时，请 AI 帮你启动。随时输入 `/guide`，就能看到你在这个流程里做到哪里、下一步做什么。如果你用两个 AI 编程工具，做完一项工作后打开另一个，输入 `/second-review`：它会检查成果并告诉你发现了什么，但不会改任何东西。
