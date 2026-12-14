# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

告诉你的编程智能体你想构建什么，dev-ready 就能为你生成一个可直接运行、并为 AI 辅助开发配置妥当的 FastAPI + React 应用。

## 快速开始

1. 按你的工作环境，选择一种方式将 `dev-ready` 技能安装到你的编程智能体中。在终端中：

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

   或者直接从 GitHub（`MoofonLi/dev-ready`）以插件形式安装——适合 Claude Desktop 以及其他应用或 IDE 会话。在 Claude Desktop 中，打开 **Customize → Plugins**，选择 **Add → Add marketplace → Add from a repository**，输入 `MoofonLi/dev-ready`，然后在插件列表中安装 `dev-ready`。之后请在 Claude Desktop 的 **Code** 标签页中使用它，它直接在你的电脑上运行；一般对话和 Cowork 运行在连不到你终端的沙盒里，dev-ready 无法在那里创建项目。在 Claude Code、Codex 与 Antigravity 中，运行下方对应的命令；在 IBM Bob 中，把 `MoofonLi/dev-ready` 仓库添加为插件来源，然后安装 `dev-ready`。

```text
# Claude Code (inside a session)
/plugin marketplace add MoofonLi/dev-ready
/plugin install dev-ready@dev-ready

# Claude Code (from a terminal, where /plugin is unavailable, such as the VS Code extension)
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready

# Codex (then install dev-ready from the marketplace it adds)
codex plugin marketplace add MoofonLi/dev-ready

# Antigravity
agy plugin install https://github.com/MoofonLi/dev-ready
```

2. 打开 Claude Code、Claude Desktop（Code 标签页）、Codex、Antigravity 或 IBM Bob，直接用你自己的语言说出需求：

> “用 dev-ready 帮小型工作室搭建一个客户账单门户网站。”

3. 运行智能体提供的两条启动命令（`prestart.sh` 与 `docker compose watch`），然后打开 `http://localhost:8000`。

## 这项技能会为你做什么

- 先询问使用哪种语言，之后每条消息都坚持使用它，并在执行任何改动前检查 `uv`、Docker 与 `git`。
- 用浅白的语言进行七个问题的简短访谈，一次只问一个并附上建议答案——你要做什么、是否涉及登录、支付或个人数据、项目文件夹放在哪里、你想掌控多少、外观风格、一组按你的应用量身搭配、只需一句“好”即可确认的可选辅助工具，以及计划部署的位置——然后展示一条固定版本的 `uvx dev-ready` 命令供你确认。
- 基于经 CI 验证的固定提交生成项目，并将你的选择记录到 `AGENTS.md` 的 `## Project context` 中，绝不写入任何密钥。
- 提供初始超级管理员设置、运行所选流程的初始化配置、在选用 FastAPI Cloud 时提供部署分支对齐建议，并询问是否创建首个 Git 提交。
- 交接两条启动命令，说明如何开始使用所选流程并附上你所用语言的流程指南链接，提醒你在新项目目录中开启全新的智能体会话，并告知准备上线时可输入 `/deploy`。

## 你会得到什么

- **全栈底座**：每个生成的项目都基于 [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) 的固定提交，集成 FastAPI、React、PostgreSQL 与 Docker Compose，React 由后端在 `:8000` 提供服务，本地邮件由 Mailpit 捕获。
- **智能体配置**：包含 `AGENTS.md`、`CLAUDE.md`（`@AGENTS.md`）、位于 `.agents/skills/` 的规范技能目录，以及纳入版本控制、指向它的 `.claude/skills` 与 `.bob/skills` 符号链接，让 Claude、Codex、Antigravity 与 IBM Bob 读取完全相同的文件。
- **Agent Guard Hooks**：一个仅用标准库的脚本 `.agents/hooks/guard.py` 接入全部四种智能体，阻止手动修改自动生成的前端 API 客户端，在 `docker compose down -v` 清空数据库前要求你明确同意（Claude 和 Antigravity 会询问，Codex 和 IBM Bob 会直接拦下），并在智能体结束回合前对本回合改动过的文件运行快速 lint 检查。
- **工程流程**：一套结构化开发流程（`mattpocock`、`superpowers` 或 `addyosmani`）、`docs/architecture.md` 与 `docs/requirements.md` 文档骨架，以及写入项目 `README.md` 的场景到技能路由表。
- **可选 `--with` 增强项**：按需启用 `security-audit`、`react-doctor`、`webapp-testing`、`caveman`（简短回复）、`i-have-adhd`（结构清晰、易于浏览的回复）、`graphify`（本地代码地图）、`frontend-design` 以及 `design-*` 设计参考。每个 `design-*` 设计参考都会自动带上 `frontend-design`，让品牌风格与落地它的设计功力一起到位。
- **内置 `deploy` 技能**：仅由用户触发的 `/deploy` 技能，负责配置 GitHub Secrets 与 Variables、执行上线前检查、轮询线上健康检查，并按日期为每次上线打标签。

## 工程流程

- **`mattpocock`**（默认）—— 由你在同一工作会话中逐步手动触发技能，从推敲想法、编写规格说明到 TDD 实现与代码审查（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md)）。
- **`superpowers`** —— 由智能体驱动的流程，模型会从头脑风暴与规划推进到并行子智能体执行与完成前验证（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md)）。
- **`addyosmani`** —— 由智能体驱动的流程，涵盖前期规格制定、渐进式实现、安全与性能加固以及上线准备（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md)）。

## 保持技能更新

生成的每一个文件从第一天起都完全归你所有。当 dev-ready 发布新版本时，先更新 `dev-ready` 技能本身，因为它固定了所运行的 dev-ready 版本：

```bash
npx skills update dev-ready
```

如果你是以插件形式安装的，请改用智能体的插件管理器更新 `dev-ready` 插件——例如在 Claude Code 中运行 `/plugin marketplace update dev-ready`。

然后让你的编程智能体在项目中运行 `dev-ready` 技能的更新模式：它会刷新 `.agents/skills/` 中未改动的技能，在修改任何你编辑过的技能前先展示差异对比，且绝不触碰应用代码、`.env` 或 `## Project context`。

## 环境要求

需要 Python 3.12+（推荐使用 [uv](https://docs.astral.sh/uv/)）以及生成时访问 `github.com` 的网络连接。运行应用栈需要 Docker；提交记录、技能更新与 `/deploy` 需要 `git`（`/deploy` 还需安装 `gh`）。支持 macOS、Linux，以及通过 WSL 使用的 Windows。

## 进阶：直接使用命令行

如果你已经明确所需参数，也可以直接运行非交互式 CLI：

```bash
uvx dev-ready init my-app
```

关于 `--dir`、`--flow`、`--with` 及退出码的完整说明，请参阅 [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md)。

## 参与贡献与许可证

仓库开发规范与命令请参阅 [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md)，问题反馈请提交至 [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues)。

MIT 许可证 —— 详见 [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) 与 [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md)。
