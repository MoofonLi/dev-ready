# Addy Osmani 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)

由 Addy Osmani 编写的这套流程采用模型触发模式：智能体会在工作过程中自动选择并串联各项技能，而 `/deploy` 始终只能由用户手动触发。其主链为 `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality → /shipping-and-launch`，并配有访谈澄清、调试恢复、安全加固、性能优化与可观测性等专项技能。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 微小改动 / 单一行为（需求完全明确） | `/test-driven-development → /code-review-and-quality` | 当预期行为明确时无需先写规格说明与拆解任务；先用失败测试驱动修改，并在提交前完成代码质量审查。 |
| 单次会话即可完成的功能 | `/spec-driven-development → /incremental-implementation → /test-driven-development → /code-review-and-quality` | 动代码前先写一份精炼规格说明，通过 TDD 按小而可运行的分片逐步实现，并在同一会话内完成多轴质量审查。 |
| 跨越多次会话的功能 | `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality` | 将规格说明与 `tasks/plan.md`、`tasks/todo.md` 一并持久化保存，使每次会话都能干净交付并验证一个分片。 |
| 庞大或高度模糊的目标 | `/interview-me → /spec-driven-development → /planning-and-task-breakdown` | 先用 `/interview-me` 逐题挖掘隐含假设，再用 `/idea-refine` 发散并收敛想法（涉及架构权衡时配合 `/documentation-and-adrs` 记录），再锁定规格说明与任务拆解。 |
| 缺陷或性能退化 | `/debugging-and-error-recovery → /test-driven-development → /code-review-and-quality` | 先定位根本原因（遇到延迟或查询退化时配合 `/performance-optimization`），用回归测试锁定修复方案并进行审查。 |
| 首次部署 | `/shipping-and-launch → /deploy`（由用户输入 `/deploy`） | 先运行上线就绪检查（按需配合 `/security-and-hardening` 或 `/observability-and-instrumentation`），随后由你亲自输入 `/deploy` 来配置 GitHub Secrets 与 Variables、确认线上健康检查并按日期打标签。 |
| 后续每次部署 | `/shipping-and-launch → /deploy`（由用户输入 `/deploy`） | 智能体绝不会擅自上线；在 `/shipping-and-launch` 完成后，手动输入 `/deploy` 运行上线前检查、发布构建、轮询健康检查端点并创建 `vYYYY.MM.DD` 标签。 |
| 不确定该走哪条路径 | 直接询问智能体 | 描述你想做的事并询问智能体适合哪条技能路径；它会读取你项目 `README.md` 中的这张表格。 |
