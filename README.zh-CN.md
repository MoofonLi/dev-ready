# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

告诉你的编程智能体你想构建什么，dev-ready 就能为你生成一个可直接运行、并为 AI 辅助开发配置妥当的 FastAPI + React 应用。

## 快速开始

1. 安装 `dev-ready` 技能。每个智能体只选一种方式：两种都装会让技能重复出现。

**Claude Code**（也适用于 Claude Desktop 的 **Code** 标签页）

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

在 Claude Code 会话中，`/plugin marketplace add MoofonLi/dev-ready` 与 `/plugin install dev-ready@dev-ready` 效果相同。

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

然后从它添加的插件市场中安装 `dev-ready`。

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**IBM Bob**：把 `MoofonLi/dev-ready` 仓库添加为插件来源，然后安装 `dev-ready`。

**其他智能体**（在终端中；需要先安装 [Node.js](https://nodejs.org/)，`npx` 由它提供）

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. 打开你的 AI 工具，直接用你自己的语言说出需求。在 Claude Desktop 中请使用 **Code** 标签页：一般对话和 Cowork 运行在连不到你电脑的沙盒里。

> “用 dev-ready 帮小型工作室搭建一个客户账单门户网站。”

3. 运行 AI 给你的两条启动命令（`prestart.sh` 与 `docker compose watch`），然后在浏览器打开 `http://localhost:8000`。

## 这项技能会为你做什么

- 先问你想用哪种语言交谈，之后一直用它。动手修改任何东西之前，先确认你的电脑上有它需要的工具（`uv`、Docker 和 `git`）。
- 一次问一个、共七个简短问题，每题都附上建议答案：你要做什么（以及会不会处理登录、付款或个人资料）、项目文件夹放哪里、你想主导到什么程度、应用要长什么样、要加哪些额外帮手，以及之后要在哪里上线。接着给你看它要执行的那一条命令，等你同意。
- 从一个测试过、固定版本的模板建立项目，并把你的选择写进 `AGENTS.md`，让之后每次 AI 对话都知道。它绝不会在那里存密码或密钥。
- 协助你建立第一个管理员账号，完成你所选工作方式的设置，并询问是否要用 Git 存下第一个版本。
- 最后给你启动应用的两条命令，说明怎么开始和 AI 一起工作，附上你所用语言的工作方式指南链接，并告诉你准备上线时输入 `/deploy`。

## 你会得到什么

- **一个能运行的应用**：每个生成的项目都使用 FastAPI、React、PostgreSQL 与 Docker Compose，来自 [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) 的一个固定提交：Python 后端、React 网站和数据库，全部用 Docker 启动。打开 `http://localhost:8000` 就能看到，测试时应用寄出的邮件会由 Mailpit 接收。
- **各种 AI 编程工具都能用**：Claude、Codex、Antigravity 与 IBM Bob 读的是同一份说明（`AGENTS.md`）和同一套技能（`.agents/skills/`，也链接为 `.claude/skills` 与 `.bob/skills`）。
- **给 AI 的安全护栏**：一个小脚本 `.agents/hooks/guard.py` 会挡下 AI 常犯的三种错：手动修改应该自动生成的代码、没经过你同意就用 `docker compose down -v` 清空数据库（Claude 与 Antigravity 会先问你；Codex 与 IBM Bob 直接拒绝），以及没检查刚改过的文件就结束这一轮。
- **一套和 AI 合作的方式**：三种工程流程之一（见下方），记录你要做什么（`docs/requirements.md`）和怎么做（`docs/architecture.md`）的起始文件，以及项目 `README.md` 里一张告诉你什么情况该用哪个技能的表。
- **可选的帮手**：安全检查、自动检查画面、在真的浏览器里测试、简短或好扫读的回答模式、代码地图，以及精致的外观或模仿知名产品的外观。访谈会推荐适合你应用的项目，选了某个产品的外观，就会一并带上设计技巧。
- **一条命令上线**：输入 `/deploy`，AI 会依你选的服务器设置好 GitHub，上线前检查所有东西，确认线上网站有回应，并用日期标记每个版本。

## 工程流程

工程流程就是你和 AI 怎么分工。你在访谈中选一种，每种都有一份简短指南。

- **`mattpocock`**（默认）— 每一步都由你启动。AI 会一直问你问题，直到想法清楚，再做出来并检查。适合想自己掌控、或想法还很模糊的时候（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md)）。
- **`superpowers`** — 你们一起定好计划，之后 AI 自己执行，并把工作分给全新的助手会话。适合有很多部分的大型工作（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md)）。
- **`addyosmani`** — AI 先写一份简短规格请你确认，再一小步一小步做出来，安全、速度和上线检查都包含在内。适合会有真实用户使用的应用（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md)）。

## 保持技能更新

项目里的每个文件从第一天起就由你随意修改。dev-ready 出新版本时，先更新 `dev-ready` 技能本身，因为执行哪个 dev-ready 版本是由它决定的：

```bash
npx skills update dev-ready
```

如果你是用插件安装的，改在你的 AI 工具里更新插件，例如在 Claude Code 中执行 `/plugin marketplace update dev-ready`。

然后在你的项目里，请 AI 用 dev-ready 更新项目的技能。它会刷新你没改过的技能，改动你编辑过的技能前会先给你看差异，而且绝不会碰你应用的代码、`.env` 或 `## Project context`。

## 环境要求

- 用 [uv](https://docs.astral.sh/uv/) 建立项目。需要时它会自动帮你准备 Python 3.12+。建立项目时还需要能连到 `github.com` 的网络。
- 用 Docker 运行应用。
- 用 `git` 保存版本、更新技能以及使用 `/deploy`；`/deploy` 另外需要 GitHub 的 `gh` 工具。
- 支持 macOS、Linux 和 Windows（在 WSL 里）。

## 进阶：直接使用命令行

如果你已经很清楚要什么，可以跳过访谈，自己执行 dev-ready：

```bash
uvx dev-ready init my-app
```

所有选项（`--dir`、`--flow`、`--with`）和每个退出码的意思，请见 [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md)。

## 参与贡献与许可证

仓库开发规范与命令请参阅 [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md)，问题反馈请提交至 [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues)。

MIT 许可证 —— 详见 [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) 与 [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md)。
