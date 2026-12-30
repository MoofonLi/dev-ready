# <picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/logo-dark.png"><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/logo.png" height="36" alt="dev-ready"></picture>

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml) [![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/) [![Downloads](https://img.shields.io/pypi/dm/dev-ready)](https://pypistats.org/packages/dev-ready) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | **简体中文** | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

跟你的 AI 编程工具说你想做什么，dev-ready 就会帮你生成一个马上能跑的 FastAPI + React 应用，而且已经配置好，可以直接和 AI 一起开发。

<p><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/flow.png" width="760" alt="dev-ready 流程：Prompt（flow + tools）→ App（FastAPI + React）→ Build（features + map）与 Check（guard + /verify）按功能循环 → Ship（CI + /deploy）"></p>

dev-ready 给你的是一个扎实的起点，不是设计工具。它把别人做好的东西整合在一起：[FastAPI 全栈模板](https://github.com/fastapi/full-stack-fastapi-template)、成熟的 AI 工作流程，还有各框架官方的技能；再补上项目长大后需要的东西：拦住危险指令的护栏、AI 说“完成”之前的检查，以及一步步带着你上线。

**代价是什么**：用 dev-ready 开发会用掉更多 AI，在我们的小型测试里，按标价算大约是两到四倍，其中不少花在规划、测试和检查上。换来的是底子：一个会继续长大的项目该有的 8 样东西（例如数据库迁移），用了 dev-ready 有 6 样和 7 样，没用的只有 2 样和 4 样。别期待第一版会更好看或更好用：三次新做的网站里，两次两边功能一样好，一次用了 dev-ready 反而比较差；外观则互有输赢。网站做好之后再修改，两边的表现也差不多。如果只是做一个之后不会再改的小网站，你可能不需要它。这些测试每次两边都只做一遍，由 AI 评分：[所有测试和局限](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/README.md)（英文）。

## 快速开始

1. 安装 `dev-ready` 技能。每个工具选一种装法就好，两种都装的话，技能会出现两次。

**Claude Code**（Claude Desktop 的 **Code** 标签页也一样）

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

已经在 Claude Code 里的话，直接输入 `/plugin marketplace add MoofonLi/dev-ready` 和 `/plugin install dev-ready@dev-ready` 也行。

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

然后到刚添加的插件市场里安装 `dev-ready`。

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**其他工具**（在终端里运行；要先装 [Node.js](https://nodejs.org/) 才有 `npx`）

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. 打开你的 AI 工具，用你习惯的语言说出想做什么。Claude Desktop 请用 **Code** 标签页，普通对话和 Cowork 跑在沙盒里，碰不到你的电脑。

> “用 dev-ready 帮小型工作室做一个客户账单网站。”

3. AI 问要不要启动应用时说好，它会在浏览器里帮你打开 `http://localhost:8000`。之后想再启动，跟 AI 说一声就行。

## 这个技能会帮你做什么

- 用你选的语言和你聊。动手之前，先检查你电脑上有没有 `uv`、Docker、`git` 和 Python；你同意的话，它会帮你装好缺的东西，或帮你打开 Docker。
- 问你八个简短的问题，一次一个，每个都附建议答案：要做什么（会不会涉及登录、支付或个人信息）、文件夹放哪、你想自己掌控多少（它会根据你要做的东西推荐一种流程）、你有哪些 AI 编程工具、界面长什么样、要加哪些额外帮手，以及之后部署到哪里。问完会把要运行的命令给你看，你同意了才运行。
- 用一个测试过、版本固定的模板创建项目，再把你的选择写进 `AGENTS.md`，下次 AI 就记得。密码和密钥绝不会写进去。
- 帮你建好第一个管理员账号，配置好你选的流程，再问你要不要用 Git 保存第一个版本。接着帮你启动应用，并如实告诉你：现在看到的还只是起始模板。
- 给你一张项目地图：你那个流程的步骤顺序，以及每个技能，分成「你要输入的」、「AI 自己会用的」和「一直开着的」（之后输入 `/guide` 可以再看一次，还会告诉你做到哪里了）。它也会给你那个语言的流程指南，并提醒你准备上线时输入 `/deploy`。如果你在 Mac 上用 Claude Desktop，它还能直接在项目文件夹里帮你开好下一个对话，第一句话都帮你写好。

## 你会得到什么

<p><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/install.gif" width="360" alt="安装插件并创建项目"> <img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/guard.gif" width="360" alt="AI 要删除数据库之前，护栏会先问你"></p>

- **一个能跑的应用**：FastAPI、React、PostgreSQL 加 Docker Compose，用的是 [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) 的固定版本。打开 `http://localhost:8000` 就能看到；测试时发出的邮件，会被 Mailpit 拦下来给你看。
- **启动和导览**：请 AI 启动应用（如果另一个项目已经占用它要的端口，AI 会告诉你是哪一个，先问过你才暂停它，数据都会保留）；输入 `/guide` 看项目里有什么、做到哪里、下一步做什么。每个功能在 `docs/features/` 里也都有一页简短说明：从哪里打开、怎样才算正常。新开的对话从这里开始，不用翻遍代码；有改动时，`/verify` 会检查所有可能受影响的功能。
- **哪个 AI 编程工具都能用**：Claude、Codex 和 Antigravity 读的是同一份说明（`AGENTS.md`）和同一套技能（`.agents/skills/`，也链接到 `.claude/skills`）。每个项目还附带 FastAPI、SQLModel、shadcn/ui 和 TanStack Router（搭配 TanStack Query）的官方技能，AI 会照着各框架自己当前的建议写代码，而不是凭记忆猜。
- **给 AI 加上护栏**：`.agents/hooks/guard.py` 会拦住 AI 常犯的错：手动改本该自动生成的代码；用 `docker compose down -v` 把数据库清空，或用 `git push --force`、`git reset --hard` 这类 Git 命令把成果丢掉（Claude 和 Antigravity 会先问你，Codex 直接拒绝）；把所有错误都吞掉、把测试关掉、用 `@ts-ignore`、在页面里新加 `useEffect` 这类把问题藏起来的偷懒写法；以及改完文件没检查就收工，就算你全程只用 Docker 也一样。发现 AI 一再犯同一个错时，把你自己的规则加进 `.agents/hooks/project-rules.json`。它是安全网，不是锁：[看看它拦得住什么、漏掉什么](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/guard/results.md)。
- **做大了也不乱**：每个新功能都有自己的文件夹，做到第五十个，也和第一个一样好找、好改。护栏会拦住放错地方的新代码、伸手去用别的功能内部文件的代码、让已经很长的文件变得更长的改动，还有只是重复代码、或替偷懒写法找借口的注释。同一套规则，加上代码风格和类型检查，在每次 pull request 和每次推送到主分支时，也会在 GitHub 上跑一遍。没通过时 GitHub 会显示红叉；你要打开分支保护，它才会真的挡住合并。
- **说「做好了」之前先拿出证据**：AI 在说改动完成之前，会先运行 `/verify`：检查运行中的应用、用真正的浏览器点过改过的页面并截图存下来、跑测试、找出不小心留在代码里的密码和密钥，再清楚告诉你哪些通过、哪些失败、哪些不得不跳过。修问题时，它会给你看一个修之前失败、修之后通过的测试；拿不出来，就会直说还没有证明。浏览器跑在 Docker 里，不用另外安装。你也可以随时自己输入 `/verify`。
- **多一双眼睛把关**：一个 AI 负责做，另一个负责检查。如果你有两个 AI 编程工具，做完一项工作后打开另一个，输入 `/second-review`：它会用大白话告诉你应用可能会出什么问题，但不会改任何东西。只有一个工具时，会由一个全新的助手检查代码审查之后又改过的部分。
- **一套和 AI 协作的方法**：四种开发流程任选一种（见下面）；两份起步文档，记录你要做什么（`docs/requirements.md`）和怎么做（`docs/architecture.md`）；项目 `README.md` 里还有一张表，告诉你什么情况用哪个技能。
- **可选的帮手**：安全检查、自动检查界面、找出没用的遗留代码、代码结构规则、每次提交前自动检查、精简或好读的回答、代码地图、恰到好处的动画，还有精致的外观或仿知名产品的外观（会附上设计技巧）。访谈时会推荐适合你的。
- **一条命令上线**：输入 `/deploy`，AI 会为你的服务器配置好 GitHub、跑检查（包括扫描历史记录里有没有泄露的密钥）、确认网站有响应，每个版本也会标上日期。

## 开发流程

开发流程就是你和 AI 怎么分工，访谈时选一种。

- **`mattpocock`**（默认）— 每一步都由你发起。AI 会一直追问到想法清楚，再动手做、做完检查，可以在一次会话里做完，也可以拆成并行的任务。适合想自己掌控，或想法还很模糊的时候（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md)）。
- **`superpowers`** — 你们先把计划定好，AI 就自己做下去，也可以把工作分给全新的助手会话。适合零件很多的大工程（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md)）。
- **`addyosmani`** — AI 先写一份简短规格给你确认，再一小步一小步做，安全、速度和上线检查都顾到。适合真的会有人在用的应用（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md)）。
- **`pstack`** — Lauren Tan 的完整技能组。每项任务输入一条命令，AI 会挑出对应的步骤清单，让改动保持简单，并证明它能用。适合你清楚自己要什么的时候；在 Cursor 里功能最全（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.zh-CN.md)）。

## 让技能保持最新

项目里的每个文件都是你的，想怎么改都行。dev-ready 出新版时，先更新 `dev-ready` 技能，因为用哪一版 dev-ready 是记在它里面的：

```bash
npx skills update dev-ready
```

用插件装的话，就改在 AI 工具里更新插件，例如在 Claude Code 里运行 `/plugin marketplace update dev-ready`。

然后在你的项目里，让 AI 用 dev-ready 更新项目的技能。你没动过的技能会直接换新；你改过的，它会先把差异给你看。你的代码、`.env`、`## Project context`，还有你在 `.agents/hooks/project-rules.json` 里的规则，它一律不碰。

## 需要准备什么

- [uv](https://docs.astral.sh/uv/)：创建项目用，没有 Python 3.12 以上它会自己装。创建时也要能访问 `github.com`。
- Docker：运行应用用。AI 用的浏览器和密钥扫描也跑在里面，不用另外安装。
- Python 3（`python3`）：项目的启动脚本、`/verify` 和 `/guide` 会用到；Mac 上装 Apple 的 Command Line Tools 就有。
- `git`：保存版本、更新技能和 `/deploy` 都会用到；`/deploy` 还需要 GitHub 的 `gh` 工具。
- macOS、Linux 都能用，Windows 请在 WSL 里用。

## 进阶：直接用命令行

很清楚自己要什么的话，可以跳过访谈：

```bash
uvx dev-ready init my-app
```

所有选项（`--dir`、`--flow`、`--with`）和退出码，请看 [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md)。

## 参与贡献与许可

开发规范和常用命令在 [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md)，问题请到 [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues) 反馈。MIT 许可，详见 [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) 和 [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md)。
