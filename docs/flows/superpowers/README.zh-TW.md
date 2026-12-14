# Superpowers 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md) | **繁體中文**

本流程由 Jesse Vincent（Obra）打造。你們一起定好計畫後，AI 會自己一步步做下去；只有 `/deploy` 一定會等你。適合有很多部分的大型工作：AI 會把工作分給全新的助手工作階段，讓自己保持清醒。工作在它自己的分支（一份獨立的程式碼副本）上檢查完、收尾後就結束。開始時，說出你想做什麼，AI 會先和你一起發想。一般順序是 `/brainstorming → /using-git-worktrees → /writing-plans → (/subagent-driven-development or /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 小而明確的修改 | `/test-driven-development → /verification-before-completion` | AI 先寫一個會失敗的測試，做出能讓它通過的最小修改，並在說完成之前重新跑一遍檢查。 |
| 一次對話就能完成的功能 | `/brainstorming → /writing-plans → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | 你們一起定好設計，AI 寫出一步步的計畫，把每一步交給一個全新的助手邊寫測試邊完成，最後審查並收尾。 |
| 需要好幾次對話的功能 | `/brainstorming → /using-git-worktrees → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | AI 把設計和計畫存在一份獨立程式碼副本裡的 `docs/superpowers/`，下一次對話就能從上次停下的地方接著做。 |
| 很大或還不清楚的目標 | `/brainstorming → /writing-plans` | 這個流程沒有專門處理超大目標的步驟，所以用 `/brainstorming` 把想法一次縮小成一個清楚的部分，再為那個部分做計畫。 |
| 有東西壞了或變慢 | `/systematic-debugging → /test-driven-development → /verification-before-completion` | AI 先一步步追查出真正的原因再動手修，用一個會失敗的測試重現這個 bug，並確認所有測試都通過。 |
| 第一次上線 | `/finishing-a-development-branch → /deploy` （由你輸入 `/deploy`） | AI 收尾完成後，由你自己輸入 `/deploy`。它會在 GitHub 上填好伺服器需要的設定值，上線前先跑檢查，確認線上網站有回應，並用日期標記這個版本。 |
| 之後每次上線 | `/finishing-a-development-branch → /deploy` （由你輸入 `/deploy`） | AI 絕不會自己上線。`/finishing-a-development-branch` 完成後，輸入 `/deploy`：它會跑檢查、發布、確認線上網站有回應，並標記為 `vYYYY.MM.DD`。 |
| 不知道從哪裡開始 | 直接問 AI | 說出你想做的事，問它適合走哪條路；它會讀取你專案 `README.md` 裡的這張表。 |
