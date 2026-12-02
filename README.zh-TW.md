# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> 本頁是給中文讀者的重點導覽，說明 dev-ready 是什麼、產出什麼、以及如何開始使用。
> 完整的命令列參數與開發說明請見 [English README](README.md) 與 [CLI 規格](docs/cli-spec.md)。
> dev-ready 的 CLI 輸出與產生的專案檔案皆為英文，但透過技能互動時，agent 會直接使用你的語言對話（[ADR-016](docs/decisions/adr-016-language-boundary.md)、[ADR-032](docs/decisions/adr-032-v1-simplification-and-copier-free-upstream.md)）。

dev-ready 是一套搭配輕量非互動 CLI 的 Agent Skill，用來從固定並通過驗證的上游範本快速建立 AI 協作就緒的 FastAPI + React 全端專案。推薦的使用入口是先把技能安裝進你的 coding agent：

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

接著直接用中文請你的 agent 建立專案。技能會先與你確認專案需求、執行固定版本的 `uvx dev-ready` 產生專案，接著把專案背景寫入 `AGENTS.md` 的 `## Project context`、在第一次啟動前協助設定初始管理員帳號與開發流程，並詢問是否建立第一個 Git commit。若已知選項，也可直接執行非互動指令：

```bash
uvx dev-ready init my-app
```

產生過程不會抓取未測試的「最新版」，也不會留下半成品：空目錄採用單次原子搬移；已有內容的目錄只要頂層名稱不衝突即可安全寫入，絕不觸碰或刪除你原有的檔案。

## 你會得到什麼

一個以 [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) 固定版本為基底的專案（FastAPI、SQLModel、PostgreSQL、React 前端整合由 FastAPI 服務於 `:8000`、本機信件由 Mailpit 接收、Docker Compose 編排），並加上：

- **共用的規則與技能目錄** — `AGENTS.md`、`CLAUDE.md`（`@AGENTS.md`）、位於 `.agents/skills/` 的實體技能，以及一條可進版控的相對連結 `.claude/skills -> ../.agents/skills`，讓 Antigravity 與 Claude Code 在 clone 後直接讀取同一份技能，無須額外同步。
- **三套可選的 Engineering Flow** — 預設為使用者逐步驅動的 `mattpocock`，也可選擇由模型驅動的 `superpowers` 或 `addyosmani`，並內建 `docs/architecture.md` 與 `docs/requirements.md` 文件骨架。
- **精簡可選的強化項目** — 需要時再加掛安全稽核、React 健檢、瀏覽器測試、前端介面設計與各品牌設計語言參考文件。
- **本機開發預設 `.env` 與完整所有權** — 依循上游設計保留本機開發專用的 `.env`（部署機密請依部署文件設定，切勿寫入 `.env`）。專案自產生起即完全屬於你；日後若想拉取新版技能，請讓 agent 執行技能的更新模式（已移除舊版 CLI 的檢查與升級子指令），它會透過 Git 紀錄比對差異，絕不更動應用程式碼、`.env` 或你的 `Project context`。

## 環境需求

- Python 3.12 以上（推薦使用 [uv](https://docs.astral.sh/uv/)）與連往 `github.com` 的網路
- **產生專案不需要安裝 git，也不需要 Docker**；Docker 僅在啟動專案容器時需要（執行技能的更新模式或初始 commit 則需要 git）
- 支援 macOS、Linux，以及透過 **WSL** 使用的 Windows 環境

## 運作方式與問題回報

版本固定值集中於套件內的 `manifest.json`。GitHub Actions 會定期為上游範本開 PR，並真的產生專案、執行 `prestart.sh` 與 Docker Compose 健康檢查通過後才允許合併。若遇到任何問題，歡迎至 <https://github.com/MoofonLi/dev-ready/issues> 開 issue（中文或英文皆可）。

## 授權

MIT，見 [LICENSE](LICENSE)。產生的專案包含第三方授權內容，詳見 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
