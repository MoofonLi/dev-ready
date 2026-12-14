# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | **繁體中文**

告訴你的程式開發代理你想做什麼，dev-ready 就能給你一個可直接執行、並為 AI 協作開發設定好的 FastAPI + React 應用程式。

## 快速開始

1. 安裝 `dev-ready` 技能。每個代理只選一種方式：兩種都裝會讓技能重複出現。

**Claude Code**（也適用於 Claude Desktop 的 **Code** 分頁）

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

在 Claude Code 工作階段中，`/plugin marketplace add MoofonLi/dev-ready` 與 `/plugin install dev-ready@dev-ready` 效果相同。

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

然後從它加入的外掛市集中安裝 `dev-ready`。

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**IBM Bob**：把 `MoofonLi/dev-ready` 儲存庫加入為外掛來源，然後安裝 `dev-ready`。

**其他代理**（在終端機中；需要先安裝 [Node.js](https://nodejs.org/)，`npx` 由它提供）

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. 打開你的 AI 工具，直接用你習慣的語言說出需求。在 Claude Desktop 中請使用 **Code** 分頁：一般對話和 Cowork 在連不到你電腦的沙盒裡執行。

> 「用 dev-ready 幫小型工作室建立一個客戶請款入口網站。」

3. 執行 AI 給你的兩行啟動指令（`prestart.sh` 與 `docker compose watch`），然後在瀏覽器打開 `http://localhost:8000`。

## 這項技能會為你做什麼

- 先問你想用哪種語言交談，之後一直用它。動手修改任何東西之前，先確認你的電腦上有它需要的工具（`uv`、Docker 和 `git`）。
- 一次問一個、共七個簡短問題，每題都附上建議答案：你要做什麼（以及會不會處理登入、付款或個人資料）、專案資料夾放哪裡、你想主導到什麼程度、應用程式要長什麼樣、要加哪些額外幫手，以及之後要在哪裡上線。接著給你看它要執行的那一行指令，等你同意。
- 從一個測試過、固定版本的範本建立專案，並把你的選擇寫進 `AGENTS.md`，讓之後每次 AI 對話都知道。它絕不會在那裡存密碼或金鑰。
- 協助你建立第一個管理員帳號，完成你所選工作方式的設定，並詢問是否要用 Git 存下第一個版本。
- 最後給你啟動應用程式的兩行指令，說明怎麼開始和 AI 一起工作，附上你所用語言的工作方式指南連結，並告訴你準備上線時輸入 `/deploy`。

## 你會得到什麼

- **一個能運作的應用程式**：每個產生的專案都使用 FastAPI、React、PostgreSQL 與 Docker Compose，來自 [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) 的一個固定版本：Python 後端、React 網站和資料庫，全部用 Docker 啟動。打開 `http://localhost:8000` 就能看到，測試時應用程式寄出的信件會由 Mailpit 接收。
- **各種 AI 寫程式工具都能用**：Claude、Codex、Antigravity 與 IBM Bob 讀的是同一份說明（`AGENTS.md`）和同一套技能（`.agents/skills/`，也連結為 `.claude/skills` 與 `.bob/skills`）。
- **給 AI 的安全護欄**：一個小程式 `.agents/hooks/guard.py` 會擋下 AI 常犯的三種錯：手動修改應該自動產生的程式碼、沒經過你同意就用 `docker compose down -v` 清空資料庫（Claude 與 Antigravity 會先問你；Codex 與 IBM Bob 直接拒絕），以及沒檢查剛改過的檔案就結束這一輪。
- **一套和 AI 合作的方式**：三種開發流程之一（見下方），記錄你要做什麼（`docs/requirements.md`）和怎麼做（`docs/architecture.md`）的起始文件，以及專案 `README.md` 裡一張告訴你什麼情況該用哪個技能的表。
- **可選的幫手**：資安檢查、自動檢查畫面、在真的瀏覽器裡測試、簡短或好掃讀的回答模式、程式碼地圖，以及精緻的外觀或模仿知名產品的外觀。訪談會推薦適合你應用程式的項目，選了某個產品的外觀，就會一併帶上設計技巧。
- **一行指令上線**：輸入 `/deploy`，AI 會依你選的伺服器設定好 GitHub，上線前檢查所有東西，確認線上網站有回應，並用日期標記每個版本。

## 開發流程

開發流程就是你和 AI 怎麼分工。你在訪談中選一種，每種都有一份簡短指南。

- **`mattpocock`**（預設）— 每一步都由你啟動。AI 會一直問你問題，直到想法清楚，再做出來並檢查。適合想自己掌控、或想法還很模糊的時候（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)）。
- **`superpowers`** — 你們一起定好計畫，之後 AI 自己執行，並把工作分給全新的助手工作階段。適合有很多部分的大型工作（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)）。
- **`addyosmani`** — AI 先寫一份簡短規格請你確認，再一小步一小步做出來，安全、速度和上線檢查都包含在內。適合會有真實使用者使用的應用程式（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)）。

## 保持技能更新

專案裡的每個檔案從第一天起就由你隨意修改。dev-ready 出新版本時，先更新 `dev-ready` 技能本身，因為執行哪個 dev-ready 版本是由它決定的：

```bash
npx skills update dev-ready
```

如果你是用外掛安裝的，改在你的 AI 工具裡更新外掛，例如在 Claude Code 中執行 `/plugin marketplace update dev-ready`。

然後在你的專案裡，請 AI 用 dev-ready 更新專案的技能。它會更新你沒改過的技能，改動你編輯過的技能前會先給你看差異，而且絕不會碰你應用程式的程式碼、`.env` 或 `## Project context`。

## 環境需求

- 用 [uv](https://docs.astral.sh/uv/) 建立專案。需要時它會自動幫你準備 Python 3.12 以上的版本。建立專案時還需要能連到 `github.com` 的網路。
- 用 Docker 執行應用程式。
- 用 `git` 儲存版本、更新技能以及使用 `/deploy`；`/deploy` 另外需要 GitHub 的 `gh` 工具。
- 支援 macOS、Linux 和 Windows（在 WSL 裡）。

## 進階：直接使用命令列

如果你已經很清楚要什麼，可以跳過訪談，自己執行 dev-ready：

```bash
uvx dev-ready init my-app
```

所有選項（`--dir`、`--flow`、`--with`）和每個結束代碼的意思，請見 [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md)。

## 參與貢獻與授權

儲存庫開發規範與指令請見 [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md)，問題回報請至 [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues)。

MIT 授權 —— 詳見 [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) 與 [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md)。
