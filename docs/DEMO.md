# 五分鐘展示腳本

1. 先建置啟動 Podman，打開 http://127.0.0.1:8765，說明這是延續作業 2、3 的單一目標導向 Agent。
2. 在底部選取 data/dependency.json，確認匯入。指出 A_report 的前置是 Z_read，來源為模擬資料。
3. 產生草稿。說明先 Z_read 再 A_report；展開 trace，展示決策、真實 Tool Call、Observation、驗證結果。
4. 確認草稿，下載 CSV，再於歷史列表檢視同一版本。重新載入頁面，示範資料仍在。
5. 先產生一份草稿，再把 Z_read 標為完成。舊草稿會失效，重新產生後只排 A_report。歷史保留先前完整版本。
6. 匯入 data/unknown.json，示範期限不明時要求補充；再匯入 data/short.json，示範回報尚缺 60 分鐘，沒有逾期配置。
7. 回 GitHub Actions 展示最新 Final workflow 的成功狀態與 artifact。打開 evidence/comparison/results.csv 與報告，說明 9/16 → 16/16 是同一診斷集的前後比較，未宣稱泛化。

可能被問：為何不用 LLM？答：本版輸入已由使用者確認，核心是可精確檢查的排程與狀態；課程允許依需求選技術，模型不是目前必要條件。為何要 Memory？答：保存任務與歷史，重啟後可繼續工作。為何要驗證器？答：排程工具只是候選，不能把錯誤候選直接當成成功。拿掉相依狀態會如何？答：作業 2 的反例會先寫報告再讀資料。
