# <picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/logo-dark.png"><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/logo.png" height="36" alt="dev-ready"></picture>

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml) [![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/) [![Downloads](https://img.shields.io/pypi/dm/dev-ready)](https://pypistats.org/packages/dev-ready) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | **繁體中文**

跟你的 AI 寫程式工具說你想做什麼，dev-ready 就會幫你做出一個馬上能跑的 FastAPI + React 應用程式，而且已經設定好，可以直接跟 AI 一起開發。

<p><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/flow.png" width="760" alt="dev-ready 流程：Prompt（flow + tools）→ App（FastAPI + React）→ Build（features + map）與 Check（guard + /verify）按功能循環 → Ship（CI + /deploy）"></p>

dev-ready 給你的是一個扎實的起點，不是設計工具。它把別人做好的東西整合在一起：[FastAPI 全端範本](https://github.com/fastapi/full-stack-fastapi-template)、成熟的 AI 工作流程，還有各框架官方的技能；再補上專案長大後需要的東西：攔住危險指令的護欄、AI 說「完成」之前的檢查，以及一步步帶著你上線。

**代價是什麼**：用 dev-ready 開發會用掉更多 AI，在我們的小型測試裡，按牌價算大約是兩到四倍，其中不少花在規劃、測試和檢查上。換來的是底子：一個會繼續長大的專案該有的 8 樣東西（例如資料庫改版步驟），用了 dev-ready 有 6 樣和 7 樣，沒用的只有 2 樣和 4 樣。別期待第一版會更好看或更好用：三次新做的網站裡，兩次兩邊功能一樣好，一次用了 dev-ready 反而比較差；外觀則互有輸贏。網站做好之後再修改，兩邊的表現也差不多。如果只是做一個之後不會再改的小網站，你可能不需要它。這些測試每次兩邊都只做一遍，由 AI 評分：[所有測試與限制](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/README.md)（英文）。

## 快速開始

1. 安裝 `dev-ready` 技能。每個工具挑一種裝法就好，兩種都裝的話，技能會出現兩次。

**Claude Code**（Claude Desktop 的 **Code** 分頁也一樣）

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

已經在 Claude Code 裡的話，直接打 `/plugin marketplace add MoofonLi/dev-ready` 和 `/plugin install dev-ready@dev-ready` 也行。

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

接著到剛加進來的外掛市集裡安裝 `dev-ready`。

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**其他工具**（在終端機執行；要先裝 [Node.js](https://nodejs.org/) 才有 `npx`）

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. 打開你的 AI 工具，用你習慣的語言講出想做什麼。Claude Desktop 請用 **Code** 分頁，一般對話和 Cowork 跑在沙盒裡，碰不到你的電腦。

> 「用 dev-ready 幫小型工作室做一個客戶請款網站。」

3. AI 問要不要啟動網站時說好，它會在瀏覽器幫你打開 `http://localhost:8000`。之後想再啟動，跟 AI 說一聲就好。

## 這個技能會幫你做什麼

- 用你選的語言跟你聊。動手之前，先檢查你電腦上有沒有 `uv`、Docker、`git` 和 Python；你同意的話，它會幫你裝好缺的東西，或幫你打開 Docker。
- 問你八個簡短的問題，一次一題，每題都附建議答案：要做什麼（會不會碰到登入、付款或個資）、資料夾放哪、你想自己掌控多少（它會依你要做的東西推薦一種流程）、你有哪些 AI 寫程式工具、畫面長什麼樣、要加哪些額外幫手，還有之後放到哪裡上線。問完會把要執行的指令拿給你看，你說好才跑。
- 用一個測試過、版本固定的範本建立專案，再把你的選擇寫進 `AGENTS.md`，下次 AI 就記得。密碼和金鑰絕不會寫進去。
- 幫你建好第一個管理員帳號，設定好你選的流程，再問你要不要用 Git 存下第一個版本。接著幫你啟動網站，並老實告訴你：現在看到的還只是起始範本。
- 給你一張專案地圖：你那個流程的步驟順序，以及每個技能，分成「你要打的」、「AI 自己會用的」和「一直開著的」（之後打 `/guide` 可以再看一次，還會告訴你做到哪裡了）。它也會給你那個語言的流程指南，並提醒你準備上線時打 `/deploy`。如果你在 Mac 上用 Claude Desktop，它還能直接在專案資料夾幫你開好下一個對話，第一句話都幫你打好。

## 你會拿到什麼

<p><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/install.gif" width="360" alt="安裝外掛並建立專案"> <img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/guard.gif" width="360" alt="AI 要刪掉資料庫之前，護欄會先問你"></p>

- **一個能跑的應用程式**：FastAPI、React、PostgreSQL 加 Docker Compose，用的是 [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) 的固定版本。打開 `http://localhost:8000` 就看得到；測試時寄出的信，會被 Mailpit 攔下來給你看。
- **啟動和導覽**：請 AI 啟動網站（如果另一個專案已經佔用它要的連接埠，AI 會告訴你是哪一個，先問過你才把它暫停，資料都會留著）；打 `/guide` 看專案裡有什麼、做到哪裡、下一步做什麼。每個功能在 `docs/features/` 裡也都有一頁簡短說明：從哪裡打開、怎樣才算正常。新開的對話從這裡開始，不用翻遍程式碼；有修改時，`/verify` 會檢查所有可能受影響的功能。
- **哪個 AI 寫程式工具都能用**：Claude、Codex 和 Antigravity 讀的是同一份說明（`AGENTS.md`）和同一套技能（`.agents/skills/`，也連到 `.claude/skills`）。每個專案還附上 FastAPI、SQLModel、shadcn/ui 和 TanStack Router（搭配 TanStack Query）的官方技能，AI 會照著各框架自己目前的建議寫程式，而不是憑記憶猜。
- **幫 AI 裝上護欄**：`.agents/hooks/guard.py` 會擋住 AI 常犯的錯：手動改應該自動產生的程式碼；用 `docker compose down -v` 把資料庫清空，或用 `git push --force`、`git reset --hard` 這類 Git 指令把成果丟掉（Claude 和 Antigravity 會先問你，Codex 直接擋掉）；把所有錯誤都吞掉、把測試關掉、用 `@ts-ignore`、在頁面裡新加 `useEffect` 這種把問題藏起來的偷吃步；還有改完檔案沒檢查就收工，就算你全程只用 Docker 也一樣。發現 AI 一直犯同一個錯時，把你自己的規則加進 `.agents/hooks/project-rules.json`。它是安全網，不是鎖：[看看它擋得住什麼、漏掉什麼](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/guard/results.md)。
- **做大了也不亂**：每個新功能都有自己的資料夾，做到第五十個，也跟第一個一樣好找、好改。護欄會擋住放錯地方的新程式碼、伸手去用別的功能內部檔案的程式碼、讓已經很長的檔案變得更長的修改，還有只是重複程式碼、或替偷吃步找藉口的註解。同一套規則，加上程式碼風格和型別檢查，在每次 pull request 和每次推送到主分支時，也會在 GitHub 上跑一遍。沒過時 GitHub 會顯示紅叉；你要打開分支保護，它才會真的擋下合併。
- **說「做好了」之前先拿出證據**：AI 在說改動完成之前，會先跑 `/verify`：檢查執行中的應用程式、用真的瀏覽器點過改過的畫面並截圖存下來、跑測試、找出不小心留在程式碼裡的密碼和金鑰，再清楚告訴你哪些通過、哪些失敗、哪些不得不跳過。修問題時，它會給你看一個修之前失敗、修之後通過的測試；拿不出來，就會直說還沒有證明。瀏覽器跑在 Docker 裡，不用另外安裝。你也可以隨時自己打 `/verify`。
- **多一雙眼睛把關**：一個 AI 負責做，另一個負責檢查。如果你有兩個 AI 寫程式工具，做完一項工作後打開另一個，輸入 `/second-review`：它會用白話告訴你應用程式可能會出什麼問題，但不會改任何東西。只有一個工具時，會由全新的小幫手檢查程式碼審查之後又改過的部分。
- **一套跟 AI 合作的方法**：四種開發流程任選一種（見下面）；兩份起頭用的文件，記你要做什麼（`docs/requirements.md`）和怎麼做（`docs/architecture.md`）；專案 `README.md` 裡還有一張表，告訴你什麼情況用哪個技能。
- **選配的幫手**：資安檢查、自動檢查畫面、找出沒用到的殘留程式碼、程式結構規則、每次存版本前自動檢查、精簡或好讀的回答、程式碼地圖、恰到好處的動畫，還有精緻的外觀或仿知名產品的外觀（會附上設計技巧）。訪談時會推薦適合你的。
- **一行指令上線**：打 `/deploy`，AI 會替你的伺服器設定好 GitHub、跑檢查（包含掃描歷史紀錄裡有沒有外洩的金鑰）、確認網站有回應，每個版本也會標上日期。

## 開發流程

開發流程就是你跟 AI 怎麼分工，訪談時選一種。

- **`mattpocock`**（預設）— 每一步都由你開頭。AI 會一直追問到想法清楚，再動手做、做完檢查，可以在一次對話裡做完，也可以拆成平行的任務。適合想自己掌控，或想法還很模糊的時候（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)）。
- **`superpowers`** — 你們先把計畫定好，AI 就自己做下去，也可以把工作分給全新的助手工作階段。適合零件很多的大工程（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-TW.md)）。
- **`addyosmani`** — AI 先寫一份簡短規格給你確認，再一小步一小步做，安全、速度和上線檢查都顧到。適合真的會有人在用的應用程式（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-TW.md)）。
- **`pstack`** — Lauren Tan 的完整技能組。每項任務打一個指令，AI 會挑出對應的步驟清單，讓改動保持簡單，並證明它能用。適合你清楚自己要什麼的時候；在 Cursor 裡功能最全（[流程指南](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.zh-TW.md)）。

## 讓技能保持最新

專案裡的每個檔案都是你的，想怎麼改都行。dev-ready 出新版時，先更新 `dev-ready` 技能，因為要用哪一版 dev-ready 是記在它裡面的：

```bash
npx skills update dev-ready
```

用外掛裝的話，就改在 AI 工具裡更新外掛，例如在 Claude Code 裡執行 `/plugin marketplace update dev-ready`。

接著在你的專案裡，請 AI 用 dev-ready 更新專案的技能。你沒動過的技能會直接換新；你改過的，它會先把差異給你看。你的程式碼、`.env`、`## Project context`，還有你在 `.agents/hooks/project-rules.json` 裡的規則，它一律不碰。

## 需要準備什麼

- [uv](https://docs.astral.sh/uv/)：建立專案用，沒有 Python 3.12 以上它會自己裝。建立時也要連得上 `github.com`。
- Docker：跑應用程式用。AI 用的瀏覽器和金鑰掃描也跑在裡面，不用另外安裝。
- Python 3（`python3`）：專案的啟動程式、`/verify` 和 `/guide` 會用到；Mac 上裝 Apple 的 Command Line Tools 就有。
- `git`：存版本、更新技能和 `/deploy` 都會用到；`/deploy` 還需要 GitHub 的 `gh` 工具。
- macOS、Linux 都能用，Windows 請在 WSL 裡用。

## 進階：直接用命令列

很清楚自己要什麼的話，可以跳過訪談：

```bash
uvx dev-ready init my-app
```

所有選項（`--dir`、`--flow`、`--with`）和結束代碼，請看 [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md)。

## 參與貢獻與授權

開發規範和常用指令在 [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md)，問題請到 [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues) 回報。MIT 授權，詳見 [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) 和 [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md)。
