# Matt Pocock 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | **繁體中文**

本流程由 Matt Pocock 的工程技能組合而成。每一步都由你親自啟動，你不開口，流程就不會往下走。它適合想法還很模糊的時候：代理會一直追問，直到細節清楚，再在同一段對話裡把它做出來。程式碼寫好、測試通過並完成審查時，它的工作就結束了。開始時，描述你想做什麼，然後輸入 `/grill-with-docs`。主要步驟是 `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 微小修改／單一行為（需求完全明確） | `/tdd → /code-review` | 當預期行為已經確定時無須反覆追問與撰寫規格；先寫失敗測試、讓測試通過並審查變更差異（若是不影響外部行為的整理工作，也可直接執行 `/implement`）。 |
| 單一工作階段即可完成的功能 | `/grill-with-docs → /implement` | 在對話中釐清邊界情境、領域術語與架構取捨，接著直接以測試先行方式實作並執行雙軸程式碼審查，省去拆票成本。 |
| 橫跨多個工作階段的功能 | `/grill-with-docs → /to-spec → /to-tickets → /implement` | 寫下可長久留存的規格書與曳光彈工作票，讓每次工作階段只需針對一張就緒工作票執行 `/implement`，並可在任何檢查點乾淨收尾（若需深化模組邊界，事後可接續 `/improve-codebase-architecture`）。 |
| 龐大或高度模糊的目標 | `/wayfinder → /to-spec → /to-tickets → /implement` | 先繪製問題全貌、將外部文件與 API 的問題委派給 `/research` 調查，並在敲定規格書與工作票進入主鏈前先解決關鍵架構分歧（若懸而未決的是外觀或行為，先用 `/prototype` 做一個用完即丟的原型）。 |
| 錯誤或效能退化 | `/diagnosing-bugs → /tdd → /code-review` | 在修改程式碼前先以具體證據找出根本原因，用回歸測試鎖住修補結果，並審查變更內容。 |
| 第一次部署 | `/deploy` | 由使用者啟動的初次設定：確認 `gh` 與 GitHub 遠端儲存庫、依部署路線設定正式環境 Secrets 與 Variables、執行部署前檢查、輪詢線上健康檢查，並依日期建立標籤。 |
| 之後每次部署 | `/deploy` | 重新確認測試、語法檢查、CI 與資料庫遷移狀態，發布版本、驗證正式環境健康檢查端點，並標記 `vYYYY.MM.DD`（若失敗則提供退回上一版的步驟）。 |
| 不確定該選哪條路徑 | 直接詢問代理 | 描述你想做的事並詢問代理該從哪個技能開始；它會讀取你專案 `README.md` 中的這張表格。 |
