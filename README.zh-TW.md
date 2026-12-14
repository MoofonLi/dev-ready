# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | **繁體中文**

跟你的 AI 寫程式工具說你想做什麼，dev-ready 就會幫你做出一個馬上能跑的 FastAPI + React 應用程式，而且已經設定好，可以直接跟 AI 一起開發。

## 快速開始

1. 安裝 `dev-ready` 技能。每個工具挑一種裝法就好，兩種都裝的話，技能會出現兩次。

**Claude Code**（Claude Desktop 的 **Code** 分頁也一樣）

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

已經在 Claude Code 裡的話，直接打 `/plugin marketplace add MoofonLi/dev-ready` 和 `/plugin install dev-ready@dev-ready` 也可以。

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

接著到剛加進來的外掛市集裡安裝 `dev-ready`。

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**IBM Bob**：把 `MoofonLi/dev-ready` 加成外掛來源，再安裝 `dev-ready`。

**其他工具**（在終端機執行；要先裝好 [Node.js](https://nodejs.org/)，`npx` 是它附的）

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. 打開你的 AI 工具，用你平常說話的語言講出想做什麼。Claude Desktop 請用 **Code** 分頁，一般對話和 Cowork 是跑在沙盒裡的，碰不到你的電腦。

> 「用 dev-ready 幫小型工作室做一個客戶請款網站。」

3. 照 AI 給你的兩行指令把應用程式跑起來（`prestart.sh` 和 `docker compose watch`），再用瀏覽器打開 `http://localhost:8000`。

## 這個技能會幫你做什麼

- 先問你想用哪種語言聊，之後就一直用這個語言。動手之前，會先確認你電腦上有它需要的工具（`uv`、Docker 和 `git`）。
- 問你七個簡短的問題，一次一題，每題都附建議答案：你要做什麼（會不會碰到登入、付款或個資）、專案資料夾要放哪、你想自己掌控多少、畫面要長什麼樣子、要加哪些額外幫手，還有之後要放到哪裡上線。問完會把要執行的那行指令拿給你看，你說好才會跑。
- 用一個測試過、版本固定的範本建立專案，再把你的選擇寫進 `AGENTS.md`，之後每次跟 AI 對話，它都會知道。密碼和金鑰絕對不會寫進去。
- 幫你建立第一個管理員帳號，把你選的工作方式設定好，再問你要不要用 Git 存下第一個版本。
- 最後給你啟動用的兩行指令，告訴你接下來怎麼跟 AI 一起開發，附上你那個語言的流程指南，並提醒你準備上線時打 `/deploy` 就好。

## 你會拿到什麼

- **一個能跑的應用程式**：每個專案都是 FastAPI、React、PostgreSQL 加 Docker Compose，用的是 [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) 的固定版本：Python 後端、React 網站和資料庫，全部用 Docker 跑起來。打開 `http://localhost:8000` 就看得到；測試時應用程式寄出的信，會被 Mailpit 攔下來給你看。
- **哪個 AI 寫程式工具都能用**：Claude、Codex、Antigravity 和 IBM Bob 讀的是同一份說明（`AGENTS.md`）、同一套技能（`.agents/skills/`，另外也連結到 `.claude/skills` 和 `.bob/skills`）。
- **幫 AI 裝上護欄**：`.agents/hooks/guard.py` 這支小程式會擋住 AI 最常犯的三種錯：去手動改應該自動產生的程式碼；沒問過你就用 `docker compose down -v` 把資料庫清空（Claude 和 Antigravity 會先問你，Codex 和 IBM Bob 直接擋掉）；還有改完檔案沒檢查就收工。
- **一套跟 AI 合作的方法**：三種開發流程任選一種（見下面）；兩份起頭用的文件，一份記你要做什麼（`docs/requirements.md`），一份記怎麼做（`docs/architecture.md`）；還有專案 `README.md` 裡的一張表，告訴你什麼情況該用哪個技能。
- **選配的幫手**：資安檢查、自動檢查畫面、用真的瀏覽器測試、精簡或好讀的回答方式、程式碼地圖，還有精緻的外觀或仿知名產品的外觀。訪談時會推薦適合你的項目；選了某個產品的外觀，相關的設計功夫也會一起帶上。
- **一行指令上線**：打 `/deploy`，AI 就會依照你選的伺服器把 GitHub 設定好，上線前該檢查的都檢查一遍，確認網站真的有回應，每個版本也會標上日期。

## 開發流程

開發流程就是你跟 AI 怎麼分工。訪談時選一種，每一種都有一份簡短的指南。

- **`mattpocock`**（預設）— 每一步都由你來開頭。AI 會一直追問，問到想法清楚了才動手做，做完再檢查。適合想自己掌控，或想法還很模糊的時候（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)）。
- **`superpowers`** — 你們先一起把計畫定好，之後 AI 自己去做，還會把工作分給一個個全新的助手工作階段。適合零件很多的大工程（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)）。
- **`addyosmani`** — AI 先寫一份簡短的規格給你確認，再一小步一小步做，安全、速度和上線前的檢查都一併顧到。適合會有真實使用者的應用程式（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)）。

## 讓技能保持最新

專案裡的每個檔案從第一天起就是你的，想怎麼改都行。dev-ready 出新版時，先更新 `dev-ready` 技能本身，因為要用哪一版 dev-ready，是記在它裡面的：

```bash
npx skills update dev-ready
```

如果你是用外掛裝的，就改在 AI 工具裡更新外掛，例如在 Claude Code 裡執行 `/plugin marketplace update dev-ready`。

接著到你的專案裡，請 AI 用 dev-ready 更新專案的技能。你沒動過的技能會直接換成新版；你改過的，它會先把差異給你看再動手。你的程式碼、`.env` 和 `## Project context`，它一律不碰。

## 需要準備什麼

- [uv](https://docs.astral.sh/uv/)：用來建立專案。電腦上沒有 Python 3.12 以上的話，它會自己裝。建立專案時也要能連上 `github.com`。
- Docker：用來跑應用程式。
- `git`：存版本、更新技能和 `/deploy` 都會用到；`/deploy` 另外還需要 GitHub 的 `gh` 工具。
- macOS、Linux 都能用，Windows 請在 WSL 裡用。

## 進階：直接用命令列

如果你很清楚自己要什麼，可以跳過訪談，直接執行 dev-ready：

```bash
uvx dev-ready init my-app
```

所有選項（`--dir`、`--flow`、`--with`）和每個結束代碼代表什麼，請看 [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md)。

## 參與貢獻與授權

開發規範和常用指令請看 [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md)，遇到問題請到 [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues) 回報。

MIT 授權，詳見 [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) 和 [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md)。
