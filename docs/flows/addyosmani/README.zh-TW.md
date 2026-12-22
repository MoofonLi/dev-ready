# Addy Osmani 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md) | **繁體中文**

這套流程由 Addy Osmani 打造。AI 照著一份簡短的書面規格帶你走每一步，只有 `/deploy` 一定會等你。適合真的會有人在用的應用程式：安全、速度和監控的檢查都內建在步驟裡。上線檢查清單全部打勾，就算完成。開始時，說出你想做什麼，AI 會先寫一份簡短規格請你確認。一般順序是 `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality → /shipping-and-launch`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 小而明確的修改 | `/test-driven-development → /code-review-and-quality` | 你已經知道要改什麼，就跳過規格。AI 先寫一個會失敗的測試，讓它通過，存檔前再檢查一次。 |
| 一次對話就能完成的功能 | `/spec-driven-development → /incremental-implementation → /test-driven-development → /code-review-and-quality` | AI 動手前先寫一份簡短規格，再一小塊一小塊做，每塊都能單獨運作，同一次對話裡就把品質檢查完。 |
| 需要好幾次對話的功能 | `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality` | AI 把規格連同計畫（`tasks/plan.md`）和待辦清單（`tasks/todo.md`）存起來，每次對話完成並檢查一塊。 |
| 很大或還不清楚的目標 | `/interview-me → /spec-driven-development → /planning-and-task-breakdown` | AI 一次問你一題，把你還沒講到的事挖出來，用 `/idea-refine` 把想法磨清楚，用 `/documentation-and-adrs` 記下重大的設計決定，之後才寫規格和任務。 |
| 有東西壞了或變慢 | `/debugging-and-error-recovery → /test-driven-development → /code-review-and-quality` | AI 先找出真正的原因（變慢的話會加上 `/performance-optimization`），補一個測試讓 bug 不會再出現，最後檢查修好了沒。 |
| 第一次上線 | `/shipping-and-launch → /deploy` （由你輸入 `/deploy`） | AI 先跑上線前的檢查，需要時加上 `/security-and-hardening` 或 `/observability-and-instrumentation`。接著由你自己打 `/deploy`：它會填好 GitHub 設定、確認網站有回應，再用日期標記這個版本。 |
| 之後每次上線 | `/shipping-and-launch → /deploy` （由你輸入 `/deploy`） | AI 絕不會自己上線。`/shipping-and-launch` 做完後，打 `/deploy`：它會跑檢查、發布、確認網站有回應，並標上 `vYYYY.MM.DD`。 |
| 不知道從哪裡開始 | 直接問 AI | 說出你想做的事，問它哪條路適合。它會去看你專案 `README.md` 裡的這張表。 |

不管是哪種情境，AI 在說一個看得到的改動完成之前，都會先跑 `/verify`：它會檢查在 `http://localhost:8000` 執行中的應用程式，把改過的畫面截圖存到 `.scratch/evidence/`，確認程式碼裡沒有留下密碼或金鑰，再告訴你哪些檢查通過、哪些失敗，以及哪些不得不跳過、為什麼。你也可以隨時自己打 `/verify`。網站沒在跑的時候，請 AI 幫你啟動。隨時打 `/guide`，就能看到你在這個流程裡做到哪裡、下一步做什麼。如果你用兩個 AI 寫程式工具，做完一項工作後打開另一個，輸入 `/second-review`：它會檢查成果並告訴你發現了什麼，但不會改任何東西。
