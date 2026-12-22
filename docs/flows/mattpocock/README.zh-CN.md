# Matt Pocock 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)

这套流程来自 Matt Pocock 的工程技能。每一步都由你发起，你不开口，它就不往下走。适合想法还很模糊的时候：AI 会一直追问，问到细节清楚才动手。代码写好、测试通过、检查完毕，就算完成。开始时，说出你想做什么，再输入 `/grill-with-docs`。一般顺序是 `/grill-with-docs → /to-spec → /to-tickets → /implement 或 /implement-spec → /improve-codebase-architecture`。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 小而明确的修改 | `/tdd → /code-review` | 你已经知道要改什么，就不用再问了。AI 先写一个会失败的测试，让它通过，再检查自己改的地方。只是整理代码、不改功能的话，用 `/implement` 就行。 |
| 一次对话就能完成的功能 | `/grill-with-docs → /implement` | AI 先问到棘手的情况都清楚，再边写测试边做，做完顺手检查，一次对话搞定。 |
| 需要好几次对话的功能 | `/grill-with-docs → /to-spec → /to-tickets → /implement 或 /implement-spec` | AI 把计划写下来，拆成小任务。之后每开一次新对话，就用 `/implement` 做一个任务，随时都能停。也可以只输入一次 `/implement-spec`：彼此不依赖的任务，AI 会同时开工，每个任务各用一份代码副本，最后合并到同一个分支上。结束一段对话前，输入 `/handoff`，AI 会写一份简短的交接笔记，让下一次对话接着做。代码开始变乱时，跑一下 `/improve-codebase-architecture`。 |
| 很大或还不清楚的目标 | `/wayfinder → /to-spec → /to-tickets → /implement` | AI 先陪你把问题摸清楚：外部服务的问题交给 `/research` 去查；想先看看东西长什么样、怎么运作，就用 `/prototype` 做个用完就扔的原型。最后才写计划和任务。 |
| 有东西坏了或变慢 | `/diagnosing-bugs → /tdd → /code-review` | AI 先拿证据找到真正的原因才动代码，再补一个测试，让同样的 bug 不会再出现，最后检查修好了没有。 |
| 第一次上线 | `/deploy` | 这一步要你自己输入。AI 会检查 GitHub 配置、填好服务器要的设置、上线前跑一轮检查、确认网站有响应，再用日期标记这个版本。如果有一步需要你去外部服务的后台操作（比如 API 密钥、登录用的应用、域名），输入 `/wizard`，AI 会写一个脚本，一步一步带你操作，并帮你把拿到的值存好。 |
| 之后每次上线 | `/deploy` | AI 会重跑测试和检查、发布新版、确认网站有响应，并标上 `vYYYY.MM.DD`。出了问题，它会告诉你怎么回滚到上一版。 |
| 不知道从哪里开始 | 直接询问 AI | 说出你想做的事，问它该从哪个技能开始。它会去看你项目 `README.md` 里的这张表。 |

不管是哪种情况，也不管是用 `/implement` 还是 `/implement-spec` 做的，AI 在说一个看得见的改动完成之前，都会先运行 `/verify`：它会检查在 `http://localhost:8000` 运行中的应用，把改动过的页面截图存到 `.scratch/evidence/`，确认代码里没有留下密码或密钥，再告诉你哪些检查通过了、哪些失败了，以及哪些不得不跳过、为什么。你也可以随时自己输入 `/verify`。应用没在运行时，请 AI 帮你启动。随时输入 `/guide`，就能看到你在这个流程里做到哪里、下一步做什么。如果看不懂 AI 的回答，输入 `/wait-what`：它会补上一点背景，用简短、简单的句子重新解释。如果你用两个 AI 编程工具，做完一项工作后打开另一个，输入 `/second-review`：它会检查成果并告诉你发现了什么，但不会改任何东西。
