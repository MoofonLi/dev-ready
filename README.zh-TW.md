# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | **繁體中文**

告訴你的程式開發代理你想做什麼，dev-ready 就能給你一個可直接執行、並為 AI 協作開發設定好的 FastAPI + React 應用程式。

## 快速開始

1. 依你的工作環境，選擇一種方式將 `dev-ready` 技能安裝進你的程式開發代理。在終端機中：

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

   或者直接從 GitHub（`MoofonLi/dev-ready`）以外掛形式安裝——適合 Claude Desktop 以及其他應用程式或 IDE 工作階段。在 Claude Desktop 中，開啟 **Customize → Plugins**，選擇 **Add → Add marketplace → Add from a repository**，輸入 `MoofonLi/dev-ready`，然後在外掛清單中安裝 `dev-ready`。之後請在 Claude Desktop 的 **Code** 分頁中使用它，它直接在你的電腦上執行；一般對話和 Cowork 在連不到你終端機的沙盒裡執行，dev-ready 沒辦法在那裡建立專案。在 Claude Code、Codex 與 Antigravity 中，執行下方對應的指令；在 IBM Bob 中，把 `MoofonLi/dev-ready` 儲存庫加入為外掛來源，然後安裝 `dev-ready`。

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

2. 打開 Claude Code、Claude Desktop（Code 分頁）、Codex、Antigravity 或 IBM Bob，直接用你習慣的語言說出需求：

> 「用 dev-ready 幫小型工作室建立一個客戶請款入口網站。」

3. 執行代理提供的兩行啟動指令（`prestart.sh` 與 `docker compose watch`），接著打開 `http://localhost:8000`。

## 這項技能會為你做什麼

- 先詢問要用哪種語言，之後每則訊息都堅持使用它，並在進行任何變更前檢查 `uv`、Docker 與 `git`。
- 用白話進行七個問題的簡短訪談，一次只問一個並附上建議答案——你要做什麼、是否涉及登入、付款或個人資料、專案資料夾放在哪裡、你想掌控多少、外觀風格、一組依你的應用程式量身搭配、只要一句「好」就能確認的可選輔助工具，以及預計部署的位置——再列出固定版本的 `uvx dev-ready` 指令請你確認。
- 從通過 CI 驗證的固定提交版本建立專案，並將你的選擇寫入 `AGENTS.md` 的 `## Project context`，絕不存入任何密碼或金鑰。
- 協助設定初始管理員帳號、執行所選開發流程的初始設定、在選用 FastAPI Cloud 時主動詢問是否對齊部署分支，並詢問是否建立第一個 Git commit。
- 交付兩行啟動指令、說明如何開始使用所選開發流程並附上你所用語言的流程指南連結、提醒你在新專案資料夾開啟新的代理工作階段，並告知準備上線時可輸入 `/deploy`。

## 你會得到什麼

- **全端基底**：每個產生的專案都基於 [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) 的固定提交版本，整合 FastAPI、React、PostgreSQL 與 Docker Compose，React 由後端於 `:8000` 提供服務，本機信件由 Mailpit 接收。
- **代理設定**：包含 `AGENTS.md`、`CLAUDE.md`（`@AGENTS.md`）、位於 `.agents/skills/` 的標準技能目錄，以及納入版控、指向它的 `.claude/skills` 與 `.bob/skills` 符號連結，讓 Claude、Codex、Antigravity 與 IBM Bob 讀取同一份檔案。
- **Agent Guard Hooks**：一支只用標準函式庫的腳本 `.agents/hooks/guard.py` 接上全部四種代理，阻止手動修改自動產生的前端 API 用戶端，在 `docker compose down -v` 清空資料庫前要求你明確同意（Claude 與 Antigravity 會詢問，Codex 與 IBM Bob 會直接擋下），並在代理結束回合前對這個回合改動過的檔案執行快速 lint 檢查。
- **開發流程**：一套結構化開發流程（`mattpocock`、`superpowers` 或 `addyosmani`）、`docs/architecture.md` 與 `docs/requirements.md` 文件骨架，以及寫入專案 `README.md` 的情境對應技能指南。
- **可選 `--with` 強化項目**：依需求加裝 `security-audit`、`react-doctor`、`webapp-testing`、`caveman`（簡短回覆）、`i-have-adhd`（結構清楚、容易瀏覽的回覆）、`graphify`（本機程式碼地圖）、`frontend-design` 與 `design-*` 設計參考。每個 `design-*` 設計參考都會自動帶上 `frontend-design`，讓品牌風格與落實它的設計功力一起到位。
- **內建 `deploy` 技能**：僅由使用者手動啟動的 `/deploy` 技能，負責設定 GitHub Secrets 與 Variables、執行部署前檢查、確認正式環境健康檢查，並依日期為每次上線加上標籤。

## 開發流程

- **`mattpocock`**（預設）—— 由你在同一個工作階段逐步手動啟動技能，從釐清想法、撰寫規格到 TDD 實作與程式碼審查（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)）。
- **`superpowers`** —— 由代理驅動的流程，模型會從腦力激盪與規劃推進到平行子代理實作與完成前驗證（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)）。
- **`addyosmani`** —— 由代理驅動的流程，涵蓋前期規格撰寫、漸進式實作、安全與效能強化以及上線準備（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)）。

## 保持技能更新

產生的每個檔案從第一天起就完全屬於你。當 dev-ready 發布新版本時，請先更新 `dev-ready` 技能本身，因為它固定了所執行的 dev-ready 版本：

```bash
npx skills update dev-ready
```

如果你是以外掛形式安裝的，請改用代理的外掛管理器更新 `dev-ready` 外掛——例如在 Claude Code 中執行 `/plugin marketplace update dev-ready`。

接著請你的程式開發代理在專案中執行 `dev-ready` 技能的更新模式：它會更新 `.agents/skills/` 中未修改過的技能，在更動任何你編輯過的技能前先顯示差異比對，且絕不觸碰應用程式碼、`.env` 或 `## Project context`。

## 環境需求

需要 Python 3.12 以上（推薦使用 [uv](https://docs.astral.sh/uv/)）以及產生專案時連往 `github.com` 的網路連線。啟動服務需要 Docker；建立提交、更新技能與執行 `/deploy` 需要 `git`（`/deploy` 另需安裝 `gh`）。支援 macOS、Linux，以及透過 WSL 使用的 Windows。

## 進階：直接使用命令列

若你已經確定所需選項，也可以直接執行非互動式 CLI：

```bash
uvx dev-ready init my-app
```

關於 `--dir`、`--flow`、`--with` 與結束代碼的詳細說明，請見 [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md)。

## 參與貢獻與授權

儲存庫開發規範與指令請見 [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md)，問題回報請至 [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues)。

MIT 授權 —— 詳見 [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) 與 [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md)。
