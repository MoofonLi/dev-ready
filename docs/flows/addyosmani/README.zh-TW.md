# Addy Osmani 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md) | **繁體中文**

本流程由 Addy Osmani 打造。AI 依照一份簡短的書面規格帶領每一步；只有 `/deploy` 一定會等你。適合會有真實使用者使用的應用程式：安全、速度和監控的檢查都包含在步驟裡。上線檢查清單完成時，它的工作就結束了。開始時，說出你想做什麼，AI 會先寫一份簡短規格請你確認。一般順序是 `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality → /shipping-and-launch`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 小而明確的修改 | `/test-driven-development → /code-review-and-quality` | 你已經知道要改什麼，就不用寫規格。AI 先寫一個會失敗的測試，再讓它通過，存檔前先檢查修改。 |
| 一次對話就能完成的功能 | `/spec-driven-development → /incremental-implementation → /test-driven-development → /code-review-and-quality` | AI 動手寫程式前先寫一份簡短規格，把功能拆成一小塊一小塊、每塊都能單獨運作，並在同一次對話裡檢查品質。 |
| 需要好幾次對話的功能 | `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality` | AI 把規格連同計畫（`tasks/plan.md`）和待辦清單（`tasks/todo.md`）一起存下來，每次對話完成並檢查其中一塊。 |
| 很大或還不清楚的目標 | `/interview-me → /spec-driven-development → /planning-and-task-breakdown` | AI 一次問你一個問題，找出你還沒說出口的想法，用 `/idea-refine` 把想法磨清楚，並用 `/documentation-and-adrs` 記下重大的設計決定，之後才寫規格和任務。 |
| 有東西壞了或變慢 | `/debugging-and-error-recovery → /test-driven-development → /code-review-and-quality` | AI 先找出真正的原因（變慢時會加上 `/performance-optimization`），加上測試讓這個 bug 不會再出現，並檢查修正結果。 |
| 第一次上線 | `/shipping-and-launch → /deploy` （由你輸入 `/deploy`） | AI 先跑上線前檢查，需要時加上 `/security-and-hardening` 或 `/observability-and-instrumentation`。然後由你自己輸入 `/deploy`：它會填好你的 GitHub 設定，確認線上網站有回應，並用日期標記這個版本。 |
| 之後每次上線 | `/shipping-and-launch → /deploy` （由你輸入 `/deploy`） | AI 絕不會自己上線。`/shipping-and-launch` 完成後，輸入 `/deploy`：它會跑檢查、發布、確認線上網站有回應，並標記為 `vYYYY.MM.DD`。 |
| 不知道從哪裡開始 | 直接問 AI | 說出你想做的事，問它適合走哪條路；它會讀取你專案 `README.md` 裡的這張表。 |
