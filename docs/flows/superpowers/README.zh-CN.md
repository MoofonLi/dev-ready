# Superpowers 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)

由 Jesse Vincent（Obra）编写的 Superpowers 采用模型触发模式：你只需描述任务，智能体便会自动选择并串联各项技能推进，唯独 `/deploy` 始终只能由用户手动触发。其主链为 `/brainstorming → /using-git-worktrees → /writing-plans → (/subagent-driven-development 或 /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`。

| 场景 | 建议技能 | 原因 |
|---|---|---|
| 微小改动 / 单一行为（需求完全明确） | `/test-driven-development → /verification-before-completion` | 先编写失败测试、做出让测试通过的最小修改，并在宣告完成前重新运行完整的验证命令。 |
| 单次会话即可完成的功能 | `/brainstorming → /writing-plans → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | 敲定设计并写出具体实施计划，在当前会话中通过 TDD 将独立任务分发给全新子智能体执行，完成代码审查并收尾分支。 |
| 跨越多次会话的功能 | `/brainstorming → /using-git-worktrees → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | 在隔离的 Git worktree 中将设计与计划保存到 `docs/superpowers/`，便于后续会话按审查检查点继续执行 `/executing-plans`。 |
| 庞大或高度模糊的目标 | `/brainstorming → /writing-plans` | Superpowers 没有专门针对庞大目标的探索技能；最接近的步骤是 `/brainstorming`——先用它把范围收敛为每次一份聚焦的设计文档，再进入规划。 |
| 缺陷或性能退化 | `/systematic-debugging → /test-driven-development → /verification-before-completion` | 在提出修复方案前先系统性追踪根本原因，用失败测试复现问题，并确认全部测试套件通过。 |
| 首次部署 | `/finishing-a-development-branch → /deploy`（由用户输入 `/deploy`） | 等智能体完成并合入开发分支后，由你亲自输入 `/deploy` 来配置生产环境的 GitHub Secrets 与 Variables、运行上线前检查、轮询线上健康检查并按日期打标签。 |
| 后续每次部署 | `/finishing-a-development-branch → /deploy`（由用户输入 `/deploy`） | 智能体绝不会自行触发上线；当 `/finishing-a-development-branch` 完成后，手动输入 `/deploy` 运行上线前检查、发布构建、确认健康检查端点并创建 `vYYYY.MM.DD` 标签。 |
| 不确定该走哪条路径 | 直接询问智能体 | 描述你想做的事并询问智能体适用哪条路径；它会读取你项目 `README.md` 中的这张表格。 |
