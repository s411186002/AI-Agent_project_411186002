# 需求與課程規範對照

原規劃與原始碼均延續同一 CoursePilot 專案；新增介面與資料保存，沒有將未完成的文件問答宣稱為成果。

| 原設計需求 | 期末範圍與狀態 | 程式與證據 |
|---|---|---|
| FR-01 文件匯入 | 調整為已確認任務的 JSON 匯入；PDF/TXT 解析未交付 | web/app.js、service.validate_input |
| FR-02 自動擷取任務 | 調整為人工輸入任務及來源；不自動擷取 | 任務表單與輸入驗證 |
| FR-03 任務確認與修改 | 完成；含新增、修改、刪除與狀態切換 | 工作區 API、test_service |
| FR-04 可用時段與活動 | 完成可用時段；固定活動需事先扣除 | 時段表單、load_case |
| FR-05 附來源文件問答 | 延後；沒有 RAG 或問答能力 | 技術選擇明列 Not Applicable |
| FR-06 大型任務拆解 | 半小時排程拆分；語意子任務由使用者建立並指定相依 | build_schedule、相依測試 |
| FR-07 每週排程 | 完成；期限、時段、相依驗證 | production validator＋獨立 experiment checker |
| FR-08 進度與重新規劃 | 完成整項 done/pending；不支援百分比進度 | test_changed_progress_invalidates_draft |
| FR-09 資料／時段不足 | 完成；錯誤、補件、部分計畫 | 固定診斷集與 API 錯誤測試 |
| FR-10 追蹤與匯出 | 完成；確認後 CSV，SQLite 快照與歷史 | export_csv、history、ui-check |

| 課程條款 | 檢查方式 |
|---|---|
| 8.1 整合前三次成果 | archive 原始規劃、baseline HW2/HW3、期末系統 |
| 8.2 更新規劃與 8–15 頁技術報告 | 6 頁 Project_Plan_Final.pdf、10 頁 Technical_Report.pdf |
| 8.1 自我評估報告 | 2 頁 Self_Assessment.pdf |
| 8.3 可重現性 | README 安裝、設定、Build、Run、Test、輸出與除錯 |
| 8.4 至少 10–20 案例 | 16 個固定診斷案例、20 項服務／HTTP 測試及回歸 |
| 8.5 技術使用理由 | 三份報告與技術選擇表明列 Yes/No |
| Podman 必須使用 | Containerfile、Final workflow，最新綠勾待實際上傳確認 |
| 原始碼上傳 GitHub | SUBMISSION.md；套件不代表已上傳 |

36 項 unittest 的 expected / actual 在 evidence/test-results.csv；成功率計入「正確拒絕不合法輸入」，不能只理解為產生完整計畫的比例。前後比較是 HW2 baseline 對期末相依核心，HW3 與期末排程策略相同，另補強候選格式驗證；新增介面／資料保存由獨立服務測試驗證。
