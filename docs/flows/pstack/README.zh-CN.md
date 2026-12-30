# pstack 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.zh-TW.md)

这套流程来自 Lauren Tan。每项任务你只要输入一条命令，AI 就会挑出对应的步骤清单，照着做完。适合你清楚自己要什么，而且在意代码简单、真的能用的时候。AI 把能用的成果展示给你、可以交给你检查了，就算完成。开始时，输入 `/poteto-mode`，再说出你想做什么。pstack 也自带讲解、简短回答和挑战代码的方法；对它有疑问，就用 `/poteto-help` 问。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 小而明确的修改 | `/poteto-mode` | 说出要改什么。AI 会先复述你的目标，用最小的改动做到，再证明它能用。 |
| 一次对话就能完成的功能 | `/poteto-mode → /interrogate` | AI 先画出设计，再一小块一小块地做，每块都检查。对某个设计没把握时，`/interrogate` 会找几个审查者想办法挑出它的毛病。 |
| 需要好几次对话的功能 | `/poteto-mode → /ketchup` | 请 AI 写一份分阶段的计划：它会存到 `docs/plans/`，每次新对话做下一个阶段。`/ketchup` 会告诉你改了什么、哪些事在等你决定。 |
| 很大或还不清楚的目标 | `/reframe → /sharpen → /figure-it-out` | AI 先帮你找到描述这个东西的准确说法，把你的要求改得更清楚，再为这项大工程写出步骤清单。如果想法本身还没定，先回答它的问题，再让它动手。 |
| 有东西坏了或变慢 | `/poteto-mode` | AI 先找真正的原因，或先量出慢在哪里，再修好并拿出证据。想知道某个部分怎么运作，输入 `/how`；想知道当初为什么这样做，输入 `/why`。 |
| 第一次上线 | `/interrogate → /deploy` | 先让 AI 挑战一遍你的应用。然后由你输入 `/deploy`：它会填好 GitHub 设置、跑检查、确认网站有响应，再用日期标记这个版本。 |
| 之后每次上线 | `/blast-radius → /deploy` | AI 先找出这次改动可能弄坏哪些别的地方。然后输入 `/deploy`：它会跑检查、发布新版、确认网站有响应，并标上 `vYYYY.MM.DD`。 |
| 不知道从哪里开始 | 直接询问 AI | 说出你想做的事，问它哪条路适合。它会去看你项目 `README.md` 里的这张表。 |

选这套流程，不代表 AI 多了什么权限：要对外发布、把你的代码发给另一家 AI 公司、启动要付费的工作，或更改这个项目以外的设置之前，它都会先问你。`/setup-pstack` 也一样，这个可选步骤会为你所有的项目挑选 AI 模型。Cursor 支持的 pstack 功能最多，但 dev-ready 目前不会为 Cursor 配置实时防护和浏览器工具。请用 `/verify` 检查项目，留意哪些项目被跳过了。在其他工具里，AI 会读附带的说明、调整步骤，并告诉你跳过了什么。它的自动化在这里只是文件，不会自己运行。同时用好几个帮手，可能会多用掉不少 AI 额度。

不管是哪种情况，AI 在说一个看得见的改动完成之前，都会先运行 `/verify`：它会检查在 `http://localhost:8000` 运行中的应用，把改动过的页面截图存到 `.scratch/evidence/`，确认代码里没有留下密码或密钥，再告诉你哪些检查通过了、哪些失败了，以及哪些不得不跳过、为什么。你也可以随时自己输入 `/verify`。应用没在运行时，请 AI 帮你启动。随时输入 `/guide`，就能看到你在这个流程里做到哪里、下一步做什么。如果看不懂 AI 的回答，输入 `/bro`，它会用大白话再说一遍。如果你用两个 AI 编程工具，做完一项工作后打开另一个，输入 `/second-review`：它会检查成果并告诉你发现了什么，但不会改任何东西。
