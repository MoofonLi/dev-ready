# Matt Pocock 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | **繁體中文**

這套流程來自 Matt Pocock 的工程技能。每一步都由你開頭，你沒說話，它就不會往下走。適合想法還很模糊的時候：AI 會一直追問，問到細節清楚才動手。程式寫好、測試過、檢查完，就算完成。開始時，說出你想做什麼，再打 `/grill-with-docs`。一般順序是 `/grill-with-docs → /to-spec → /to-tickets → /implement 或 /implement-spec → /improve-codebase-architecture`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 小而明確的修改 | `/tdd → /code-review` | 你已經知道要改什麼，就不用再問了。AI 先寫一個會失敗的測試，讓它通過，再檢查自己改的地方。只是整理程式碼、不改功能的話，用 `/implement` 就好。 |
| 一次對話就能完成的功能 | `/grill-with-docs → /implement` | AI 先問到棘手的狀況都清楚，再邊寫測試邊做，做完順便檢查，一次對話搞定。 |
| 需要好幾次對話的功能 | `/grill-with-docs → /to-spec → /to-tickets → /implement 或 /implement-spec` | AI 把計畫寫下來，拆成小任務。之後每開一次新對話，就用 `/implement` 做一個任務，隨時都能停。也可以只打一次 `/implement-spec`：彼此不相依的任務，AI 會同時動工，每個任務各用一份程式碼副本，最後合到同一個分支上。要結束一段對話前，打 `/handoff`，AI 會寫一份簡短的交接筆記，讓下一次對話接著做。程式碼開始變亂時，跑一下 `/improve-codebase-architecture`。 |
| 很大或還不清楚的目標 | `/wayfinder → /to-spec → /to-tickets → /implement` | AI 先陪你把問題摸清楚：外部服務的問題交給 `/research` 去查；想先看看東西長怎樣、怎麼動，就用 `/prototype` 做個用完就丟的原型。最後才寫計畫和任務。 |
| 有東西壞了或變慢 | `/diagnosing-bugs → /tdd → /code-review` | AI 先拿證據找出真正的原因才動程式碼，再補一個測試，讓同樣的 bug 不會再出現，最後檢查修好了沒。 |
| 第一次上線 | `/deploy` | 這個要你自己打。AI 會檢查 GitHub 設定、填好伺服器要的設定、上線前跑一輪檢查、確認網站有回應，再用日期標記這個版本。如果有一步需要你到外部服務的後台操作（像是 API 金鑰、登入用的應用程式、網域名稱），打 `/wizard`，AI 會寫一支腳本，一步一步帶你點，並幫你把拿到的值存好。 |
| 之後每次上線 | `/deploy` | AI 會重跑測試和檢查、發布新版、確認網站有回應，並標上 `vYYYY.MM.DD`。出問題的話，它會告訴你怎麼退回上一版。 |
| 不知道從哪裡開始 | 直接問 AI | 說出你想做的事，問它該從哪個技能開始。它會去看你專案 `README.md` 裡的這張表。 |

不管是哪種情境，也不管是用 `/implement` 還是 `/implement-spec` 做的，AI 在說一個看得到的改動完成之前，都會先跑 `/verify`：它會檢查在 `http://localhost:8000` 執行中的應用程式，把改過的畫面截圖存到 `.scratch/evidence/`，確認程式碼裡沒有留下密碼或金鑰，再告訴你哪些檢查通過、哪些失敗，以及哪些不得不跳過、為什麼。你也可以隨時自己打 `/verify`。網站沒在跑的時候，請 AI 幫你啟動。隨時打 `/guide`，就能看到你在這個流程裡做到哪裡、下一步做什麼。如果看不懂 AI 的回答，輸入 `/wait-what`：它會補上一點背景，用簡短、簡單的句子重新解釋。如果你用兩個 AI 寫程式工具，做完一項工作後打開另一個，輸入 `/second-review`：它會檢查成果並告訴你發現了什麼，但不會改任何東西。
