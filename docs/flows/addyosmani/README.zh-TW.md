# Addy Osmani 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.zh-CN.md) | **繁體中文**

本流程由 Addy Osmani 撰寫。代理根據一份書面規格書推動每一步；只有 `/deploy` 永遠等你親自啟動。它適合要正式上線、給真實使用者使用的應用，因為安全、速度與監控檢查都內建在步驟裡。它的工作在一份上線檢查清單處結束。開始時，描述你想做什麼，代理會先寫一份簡短的規格書並請你確認。主要步驟是 `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality → /shipping-and-launch`。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 微小修改／單一行為（需求完全明確） | `/test-driven-development → /code-review-and-quality` | 當預期行為已經明確時無須先寫規格與拆解任務；直接以失敗測試驅動修改，並在提交前完成品質審查。 |
| 單一工作階段即可完成的功能 | `/spec-driven-development → /incremental-implementation → /test-driven-development → /code-review-and-quality` | 修改程式碼前先寫下精簡規格，透過 TDD 以小而可運作的切片逐步實作，並在同一工作階段完成多面向品質審查。 |
| 橫跨多個工作階段的功能 | `/spec-driven-development → /planning-and-task-breakdown → /incremental-implementation → /test-driven-development → /code-review-and-quality` | 將規格書連同 `tasks/plan.md` 與 `tasks/todo.md` 保存下來，讓每次工作階段都能乾淨交付並驗證一個切片。 |
| 龐大或高度模糊的目標 | `/interview-me → /spec-driven-development → /planning-and-task-breakdown` | 先透過 `/interview-me` 一次一題挖掘隱含假設，再用 `/idea-refine` 發散並收斂想法（涉及架構取捨時搭配 `/documentation-and-adrs` 記錄），再鎖定規格書與任務拆解。 |
| 錯誤或效能退化 | `/debugging-and-error-recovery → /test-driven-development → /code-review-and-quality` | 先找出根本原因（若為延遲或查詢退化可搭配 `/performance-optimization`），用回歸測試鎖住修補結果並進行審查。 |
| 第一次部署 | `/shipping-and-launch → /deploy`（由使用者輸入 `/deploy`） | 先執行上線準備檢查（視需求搭配 `/security-and-hardening` 或 `/observability-and-instrumentation`），接著由你親自輸入 `/deploy` 設定 GitHub Secrets 與 Variables、確認線上健康檢查，並依日期建立標籤。 |
| 之後每次部署 | `/shipping-and-launch → /deploy`（由使用者輸入 `/deploy`） | 代理絕不會自行啟動部署；待 `/shipping-and-launch` 完成後，請輸入 `/deploy` 執行部署前檢查、發布版本、輪詢健康檢查端點並標記 `vYYYY.MM.DD`。 |
| 不確定該選哪條路徑 | 直接詢問代理 | 描述你想做的事並詢問代理適合哪條技能路徑；它會讀取你專案 `README.md` 中的這張表格。 |
