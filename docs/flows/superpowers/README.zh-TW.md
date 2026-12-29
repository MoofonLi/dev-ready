# Superpowers 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md) | **繁體中文**

這套流程由 Jesse Vincent（Obra）打造。計畫一談好，AI 就自己一路做下去，只有 `/deploy` 一定會等你。適合零件很多的大工程：AI 可以把工作分給一個個全新的助手工作階段，讓自己保持清醒。工作在獨立分支（Git 裡另開的一條工作線）上檢查完、收好尾，就算完成。開始時，說出你想做什麼就好，AI 會先跟你一起發想。一般順序是 `/brainstorming → /writing-plans → /using-git-worktrees → (/subagent-driven-development or /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 小而明確的修改 | `/test-driven-development → /verification-before-completion` | AI 先寫一個會失敗的測試，用最小的修改讓它通過，說「好了」之前會再跑一次檢查。 |
| 一次對話就能完成的功能 | `/brainstorming → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | 你們先一起定好設計，AI 再寫出一步步的計畫。它問你要怎麼做的時候，選最省、最快的「Native」：AI 自己邊寫測試邊做完每一步，最後整體檢查一次（你的 AI 工具有助手功能的話，會交給一個全新的助手），然後收尾。 |
| 需要好幾次對話的功能 | `/brainstorming → /writing-plans → /using-git-worktrees → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | AI 把設計和計畫存在 `docs/superpowers/`。如果你的 AI 工具能啟動助手，就選最仔細的「Subagent-driven」：每一步（或一組小步驟）由全新的助手來做，再由別的助手檢查。AI 會記下做完的每一步，你同意的話就放在程式碼的另一份副本裡，下次開新對話就能從那裡接著做。 |
| 很大或還不清楚的目標 | `/brainstorming → /writing-plans` | 這套流程沒有專門處理大目標的步驟。先用 `/brainstorming` 把想法縮小成一塊清楚的部分，再替那一塊做計畫。 |
| 有東西壞了或變慢 | `/systematic-debugging → /test-driven-development → /verification-before-completion` | AI 一步步追出真正的原因才動手修，用一個會失敗的測試把 bug 抓住，最後確認所有測試都通過。 |
| 第一次上線 | `/finishing-a-development-branch → /deploy` （由你輸入 `/deploy`） | AI 收好尾之後，由你自己打 `/deploy`。它會在 GitHub 上填好伺服器要的設定、上線前跑一輪檢查、確認網站有回應，再用日期標記這個版本。 |
| 之後每次上線 | `/finishing-a-development-branch → /deploy` （由你輸入 `/deploy`） | AI 絕不會自己上線。`/finishing-a-development-branch` 做完後，打 `/deploy`：它會跑檢查、發布、確認網站有回應，並標上 `vYYYY.MM.DD`。 |
| 不知道從哪裡開始 | 直接問 AI | 說出你想做的事，問它哪條路適合。它會去看你專案 `README.md` 裡的這張表。 |

不管是哪種情境，AI 在說一個看得到的改動完成之前，都會先跑 `/verify`：它會檢查在 `http://localhost:8000` 執行中的應用程式，把改過的畫面截圖存到 `.scratch/evidence/`，確認程式碼裡沒有留下密碼或金鑰，再告訴你哪些檢查通過、哪些失敗，以及哪些不得不跳過、為什麼。你也可以隨時自己打 `/verify`。網站沒在跑的時候，請 AI 幫你啟動。隨時打 `/guide`，就能看到你在這個流程裡做到哪裡、下一步做什麼。如果你用兩個 AI 寫程式工具，做完一項工作後打開另一個，輸入 `/second-review`：它會檢查成果並告訴你發現了什麼，但不會改任何東西。
