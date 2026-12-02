# Matt Pocock 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)

本流程由 Matt Pocock 的工程技能组合而成。每一步都由你亲自启动，你不开口，流程就不会往下走。它适合想法还很模糊的时候：智能体会一直追问，直到细节清楚，再在同一段对话里把它做出来。代码写好、测试通过并完成审查时，它的工作就结束了。开始时，描述你想做什么，然后输入 `/grill-with-docs`。主要步骤是 `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 微小改动 / 单一行为（需求完全明确） | `/tdd → /code-review` | 当预期行为已经明确时无需追问与编写规格说明；先写失败测试、再让测试通过并审查变更（若是不改变外部行为的清理重构，也可直接运行 `/implement`）。 |
| 单次会话即可完成的功能 | `/grill-with-docs → /implement` | 在对话中推敲边界情况、领域术语与架构权衡，随后直接以测试先行方式实现并运行双轴代码审查，免去拆单开销。 |
| 跨越多次会话的功能 | `/grill-with-docs → /to-spec → /to-tickets → /implement` | 沉淀持久化的规格说明与曳光弹任务单，使每次会话只需针对一张就绪任务单运行 `/implement`，并可在任意节点干净停下（若模块边界需要深化，可随后运行 `/improve-codebase-architecture`）。 |
| 庞大或高度模糊的目标 | `/wayfinder → /to-spec → /to-tickets → /implement` | 先梳理问题空间，将外部文档与 API 的问题交由 `/research` 子智能体调查，并在敲定规格说明与任务单进入主链之前厘清关键架构分岔（若悬而未决的是外观或行为，先用 `/prototype` 做一个用完即弃的原型）。 |
| 缺陷或性能退化 | `/diagnosing-bugs → /tdd → /code-review` | 在改动代码前凭确凿证据定位根本原因，用回归测试锁定修复方案，并对改动进行审查。 |
| 首次部署 | `/deploy` | 由用户触发的初始化配置：检查 `gh` 与 GitHub 远程仓库，按部署路线配置生产环境的 Secrets 与 Variables，执行上线前检查、轮询线上健康检查，并按日期打标签。 |
| 后续每次部署 | `/deploy` | 重新验证测试、代码检查、CI 与数据库迁移状态，发布构建、确认生产健康检查端点，并创建 `vYYYY.MM.DD` 标签（若失败则给出回滚步骤）。 |
| 不确定该走哪条路径 | 直接询问智能体 | 描述你想做的事并询问智能体该从哪项技能开始；它会读取你项目 `README.md` 中的这张表格。 |
