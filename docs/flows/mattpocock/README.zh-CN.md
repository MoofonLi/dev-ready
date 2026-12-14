# Matt Pocock 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)

本流程由 Matt Pocock 的工程技能组成。每一步都由你自己启动，你不开口，流程就不会往下走。想法还很模糊时选它：AI 会一直问你问题，直到细节清楚，再动手做出来。代码写好、测试通过、检查完毕，它的工作就结束了。开始时，说出你想做什么，然后输入 `/grill-with-docs`。一般顺序是 `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 小而明确的修改 | `/tdd → /code-review` | 你已经很清楚要改什么，就不用再问问题。AI 先写一个会失败的测试，再让它通过，最后检查自己的修改。如果只是整理代码、不改变任何行为，直接运行 `/implement` 就好。 |
| 一次对话就能完成的功能 | `/grill-with-docs → /implement` | AI 会一直问到棘手的情况都清楚为止，然后边写测试边做出来，并检查结果，全部在一次对话里完成。 |
| 需要好几次对话的功能 | `/grill-with-docs → /to-spec → /to-tickets → /implement` | AI 把计划写下来并拆成小任务，之后每次新对话用 `/implement` 接手一个任务，你随时都可以停下来。代码开始变乱时，运行 `/improve-codebase-architecture`。 |
| 很大或还不清楚的目标 | `/wayfinder → /to-spec → /to-tickets → /implement` | AI 先和你一起把问题摸清楚。关于外部服务的问题交给 `/research` 去查；需要先看看某个东西该长什么样、该怎么运作时，就用 `/prototype` 快速做一个用完即丢的原型。之后才写计划和任务。 |
| 有东西坏了或变慢 | `/diagnosing-bugs → /tdd → /code-review` | AI 先用证据找出真正的原因，再动手改代码，加上测试让这个 bug 不会再出现，最后检查修复结果。 |
| 第一次上线 | `/deploy` | 由你自己输入。AI 会检查你的 GitHub 设置，填好服务器需要的设定，上线前先跑检查，确认线上网站有回应，并用日期标记这个版本。 |
| 之后每次上线 | `/deploy` | AI 会重新跑测试和检查，发布新版本，确认线上网站有回应，并标记为 `vYYYY.MM.DD`。如果失败，它会告诉你怎么退回上一版。 |
| 不知道从哪里开始 | 直接询问 AI | 说出你想做的事，问它该从哪个技能开始；它会读取你项目 `README.md` 里的这张表。 |
