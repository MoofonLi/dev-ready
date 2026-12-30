# pstack 流程指南

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.md) | [Français](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.fr.md) | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.zh-CN.md) | **繁體中文**

這套流程來自 Lauren Tan。每項任務你只要打一個指令，AI 就會挑出對應的步驟清單，照著做完。適合你清楚自己要什麼，而且在意程式碼簡單、真的能用的時候。AI 把能用的成果拿給你看、可以交給你檢查了，就算完成。開始時，打 `/poteto-mode`，再說出你想做什麼。pstack 也自帶講解、簡短回答和挑戰程式碼的方法；對它有疑問，就用 `/poteto-help` 問。

| 情境 | 建議技能 | 原因 |
|---|---|---|
| 小而明確的修改 | `/poteto-mode` | 說出要改什麼。AI 會先複述你的目標，用最小的改動做到，再證明它能用。 |
| 一次對話就能完成的功能 | `/poteto-mode → /interrogate` | AI 先畫出設計，再一小塊一小塊地做，每塊都檢查。對某個設計沒把握時，`/interrogate` 會找幾個審查者想辦法挑出它的毛病。 |
| 需要好幾次對話的功能 | `/poteto-mode → /ketchup` | 請 AI 寫一份分階段的計畫：它會存到 `docs/plans/`，每次新對話做下一個階段。`/ketchup` 會告訴你改了什麼、哪些事在等你決定。 |
| 很大或還不清楚的目標 | `/reframe → /sharpen → /figure-it-out` | AI 先幫你找到描述這個東西的準確說法，把你的要求改得更清楚，再為這項大工程寫出步驟清單。如果想法本身還沒定，先回答它的問題，再讓它動手。 |
| 有東西壞了或變慢 | `/poteto-mode` | AI 先找真正的原因，或先量出慢在哪裡，再修好並拿出證據。想知道某個部分怎麼運作，打 `/how`；想知道當初為什麼這樣做，打 `/why`。 |
| 第一次上線 | `/interrogate → /deploy` | 先讓 AI 挑戰一遍你的應用程式。然後由你打 `/deploy`：它會填好 GitHub 設定、跑檢查、確認網站有回應，再用日期標記這個版本。 |
| 之後每次上線 | `/blast-radius → /deploy` | AI 先找出這次改動可能弄壞哪些別的地方。然後打 `/deploy`：它會跑檢查、發布新版、確認網站有回應，並標上 `vYYYY.MM.DD`。 |
| 不知道從哪裡開始 | 直接問 AI | 說出你想做的事，問它哪條路適合。它會去看你專案 `README.md` 裡的這張表。 |

選這套流程，不代表 AI 多了什麼權限：要對外發布、把你的程式碼傳給另一家 AI 公司、啟動要付費的工作，或更改這個專案以外的設定之前，它都會先問你。`/setup-pstack` 也一樣，這個可選步驟會替你所有的專案挑選 AI 模型。Cursor 支援的 pstack 功能最多，但 dev-ready 目前不會替 Cursor 設定即時防護和瀏覽器工具。請用 `/verify` 檢查專案，留意哪些項目跳過了。在其他工具裡，AI 會讀附上的說明、調整步驟，並告訴你跳過了什麼。它的自動化在這裡只是檔案，不會自己執行。同時用好幾個幫手，可能會多用掉不少 AI 額度。

不管是哪種情境，AI 在說一個看得到的改動完成之前，都會先跑 `/verify`：它會檢查在 `http://localhost:8000` 執行中的應用程式，把改過的畫面截圖存到 `.scratch/evidence/`，確認程式碼裡沒有留下密碼或金鑰，再告訴你哪些檢查通過、哪些失敗，以及哪些不得不跳過、為什麼。你也可以隨時自己打 `/verify`。網站沒在跑的時候，請 AI 幫你啟動。隨時打 `/guide`，就能看到你在這個流程裡做到哪裡、下一步做什麼。如果看不懂 AI 的回答，打 `/bro`，它會用白話再說一遍。如果你用兩個 AI 寫程式工具，做完一項工作後打開另一個，輸入 `/second-review`：它會檢查成果並告訴你發現了什麼，但不會改任何東西。
