# Matt Pocock 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | **繁體中文**

這套流程來自 Matt Pocock 的工程技能。每一步都由你開頭，你沒說話，它就不會往下走。適合想法還很模糊的時候：AI 會一直追問，問到細節清楚才動手。程式寫好、測試過、檢查完，就算完成。開始時，說出你想做什麼，再打 `/grill-with-docs`。一般順序是 `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 小而明確的修改 | `/tdd → /code-review` | 你已經知道要改什麼，就不用再問了。AI 先寫一個會失敗的測試，讓它通過，再檢查自己改的地方。只是整理程式碼、不改功能的話，用 `/implement` 就好。 |
| 一次對話就能完成的功能 | `/grill-with-docs → /implement` | AI 先問到棘手的狀況都清楚，再邊寫測試邊做，做完順便檢查，一次對話搞定。 |
| 需要好幾次對話的功能 | `/grill-with-docs → /to-spec → /to-tickets → /implement` | AI 把計畫寫下來，拆成小任務。之後每開一次新對話，就用 `/implement` 做一個任務，隨時都能停。程式碼開始變亂時，跑一下 `/improve-codebase-architecture`。 |
| 很大或還不清楚的目標 | `/wayfinder → /to-spec → /to-tickets → /implement` | AI 先陪你把問題摸清楚：外部服務的問題交給 `/research` 去查；想先看看東西長怎樣、怎麼動，就用 `/prototype` 做個用完就丟的原型。最後才寫計畫和任務。 |
| 有東西壞了或變慢 | `/diagnosing-bugs → /tdd → /code-review` | AI 先拿證據找出真正的原因才動程式碼，再補一個測試，讓同樣的 bug 不會再出現，最後檢查修好了沒。 |
| 第一次上線 | `/deploy` | 這個要你自己打。AI 會檢查 GitHub 設定、填好伺服器要的設定、上線前跑一輪檢查、確認網站有回應，再用日期標記這個版本。 |
| 之後每次上線 | `/deploy` | AI 會重跑測試和檢查、發布新版、確認網站有回應，並標上 `vYYYY.MM.DD`。出問題的話，它會告訴你怎麼退回上一版。 |
| 不知道從哪裡開始 | 直接問 AI | 說出你想做的事，問它該從哪個技能開始。它會去看你專案 `README.md` 裡的這張表。 |

不管是哪種情境，AI 在說一個看得到的改動完成之前，都會先跑 `/verify`：它會檢查在 `http://localhost:8000` 執行中的應用程式，把改過的畫面截圖存到 `.scratch/evidence/`，再告訴你哪些檢查通過、哪些失敗，以及哪些不得不跳過、為什麼。你也可以隨時自己打 `/verify`。
