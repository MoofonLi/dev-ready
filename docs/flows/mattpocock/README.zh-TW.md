# Matt Pocock 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | **繁體中文**

本流程由 Matt Pocock 的工程技能組成。每一步都由你自己啟動，你不開口，流程就不會往下走。想法還很模糊時選它：AI 會一直問你問題，直到細節清楚，再動手做出來。程式碼寫好、測試通過、檢查完畢，它的工作就結束了。開始時，說出你想做什麼，然後輸入 `/grill-with-docs`。一般順序是 `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 小而明確的修改 | `/tdd → /code-review` | 你已經很清楚要改什麼，就不用再問問題。AI 先寫一個會失敗的測試，再讓它通過，最後檢查自己的修改。如果只是整理程式碼、不改變任何行為，直接執行 `/implement` 就好。 |
| 一次對話就能完成的功能 | `/grill-with-docs → /implement` | AI 會一直問到棘手的情況都清楚為止，然後邊寫測試邊做出來，並檢查結果，全部在一次對話裡完成。 |
| 需要好幾次對話的功能 | `/grill-with-docs → /to-spec → /to-tickets → /implement` | AI 把計畫寫下來並拆成小任務，之後每次新對話用 `/implement` 接手一個任務，你隨時都可以停下來。程式碼開始變亂時，執行 `/improve-codebase-architecture`。 |
| 很大或還不清楚的目標 | `/wayfinder → /to-spec → /to-tickets → /implement` | AI 先和你一起把問題摸清楚。關於外部服務的問題交給 `/research` 去查；需要先看看某個東西該長什麼樣、該怎麼運作時，就用 `/prototype` 快速做一個用完即丟的原型。之後才寫計畫和任務。 |
| 有東西壞了或變慢 | `/diagnosing-bugs → /tdd → /code-review` | AI 先用證據找出真正的原因，再動手改程式碼，加上測試讓這個 bug 不會再出現，最後檢查修正結果。 |
| 第一次上線 | `/deploy` | 由你自己輸入。AI 會檢查你的 GitHub 設定，填好伺服器需要的設定值，上線前先跑檢查，確認線上網站有回應，並用日期標記這個版本。 |
| 之後每次上線 | `/deploy` | AI 會重新跑測試和檢查，發布新版本，確認線上網站有回應，並標記為 `vYYYY.MM.DD`。如果失敗，它會告訴你怎麼退回上一版。 |
| 不知道從哪裡開始 | 直接問 AI | 說出你想做的事，問它該從哪個技能開始；它會讀取你專案 `README.md` 裡的這張表。 |
