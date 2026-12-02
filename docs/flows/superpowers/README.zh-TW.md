# Superpowers 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.zh-CN.md) | **繁體中文**

由 Jesse Vincent（Obra）撰寫的 Superpowers 採用模型驅動模式：只要描述需求，代理就會自動挑選並串接各項技能推進，唯獨 `/deploy` 始終必須由使用者親自啟動。其主鏈為 `/brainstorming → /using-git-worktrees → /writing-plans → (/subagent-driven-development 或 /executing-plans) → /test-driven-development → /requesting-code-review → /finishing-a-development-branch`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 微小修改／單一行為（需求完全明確） | `/test-driven-development → /verification-before-completion` | 先寫下失敗測試、完成讓測試通過的最小變更，並在宣告工作完成前實際執行最新一輪驗證指令。 |
| 單一工作階段即可完成的功能 | `/brainstorming → /writing-plans → /subagent-driven-development → /requesting-code-review → /finishing-a-development-branch` | 確立設計並寫出具體實作計畫，在目前工作階段透過 TDD 將獨立任務分派給全新的子代理執行，完成審查並收尾分支。 |
| 橫跨多個工作階段的功能 | `/brainstorming → /using-git-worktrees → /writing-plans → /executing-plans → /requesting-code-review → /finishing-a-development-branch` | 在隔離的 Git worktree 中將設計與計畫存放在 `docs/superpowers/`，讓後續工作階段可依審查檢查點接續執行 `/executing-plans`。 |
| 龐大或高度模糊的目標 | `/brainstorming → /writing-plans` | Superpowers 沒有專為龐大目標設計的前期探索技能；最接近的步驟是 `/brainstorming`——先用它將範圍收斂成一次一份聚焦的設計文件，再開始規劃。 |
| 錯誤或效能退化 | `/systematic-debugging → /test-driven-development → /verification-before-completion` | 在提出修補方案前先有系統地追查根本原因，用失敗測試重現問題，並確認完整測試套件通過。 |
| 第一次部署 | `/finishing-a-development-branch → /deploy`（由使用者輸入 `/deploy`） | 待代理完成並整合開發分支後，由你親自輸入 `/deploy` 設定正式環境的 GitHub Secrets 與 Variables、執行部署前檢查、確認線上健康檢查，並依日期建立標籤。 |
| 之後每次部署 | `/finishing-a-development-branch → /deploy`（由使用者輸入 `/deploy`） | 代理絕不會自行啟動部署；待 `/finishing-a-development-branch` 完成後，請輸入 `/deploy` 執行部署前檢查、發布版本、確認健康檢查端點並標記 `vYYYY.MM.DD`。 |
| 不確定該選哪條路徑 | 直接詢問代理 | 描述你想做的事並詢問代理適用哪條路徑；它會讀取你專案 `README.md` 中的這張表格。 |
