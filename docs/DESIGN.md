# 作業 3 設計與規範對照

規範來源：課程作業 PDF 第 7–8 頁，第 7.1–7.5 節。要求延續作業 2、選擇適當技術改善、至少 10 個案例、比較 Before／After，並交更新原始碼、測試集、差異、約 2–3 頁實驗報告與結論。

## 技術範圍

| 技術 | 使用 | 說明 |
|---|---|---|
| Agent Logic／Tool | 是 | 延續作業 2，真實讀檔、規劃與獨立限制檢查 |
| State Management | 是 | 動態追蹤 remaining、ready，僅在前置全部完成後排入子任務 |
| Planning | 是 | 前置關係＋子任務期限向上傳遞，仍是有界啟發式 |
| Error Handling | 是 | 循環、缺失 ID、狀態矛盾拒絕；保留 error observation |
| LLM／ReAct | 否 | 受控有限流程由程式決策，不冒充模型推理 |
| 長期 Memory／RAG／Multi-Agent | 否 | 不屬此次實驗變因，保留期末擴充空間 |

## 工作流

```mermaid
flowchart TD
 U[使用者目標與 JSON] --> L[讀檔與原有格式檢查]
 L --> G{相依 ID 循環與狀態檢查}
 G -->|失敗| E[data_error 與 observation]
 G -->|通過| Q{查詢或規劃}
 Q -->|查詢| T[任務與來源]
 Q -->|規劃| S[建立剩餘工時及 ready 狀態]
 S --> P[傳遞後續期限並逐時段選 ready 任務]
 P --> V[原有限制及相依順序獨立驗證]
 V --> R[完整計畫 或部分計畫與缺少工時]
```

新增工具行為：load_case 驗證相依陣列並透過 DFS 拒絕循環。build_schedule 用剩餘工時管理狀態，只排 ready 任務；候選排序使用「自身與後續任務的最早期限」、自身期限、ID。validate_schedule 檢查前置配置是否全部完成、完成時間是否不晚於子任務開始。沿用 Agent.run，透過覆寫 call 選擇新增工具，保持原有流程與輸出格式。

已完成前置任務在讀取時從有效 dependencies 移除，視為規劃開始前完成；原始 JSON 保留證據。非法圖不進入排程。無法排完時不斷言數學上不可行，只回報本方法未排入的工作。

## 評分對照

| 課程項目 | 證據 |
|---|---|
| 技術改善實作 5% | coursepilot.py、tests/test_dependencies.py |
| 實驗設計 4% | experiment.py、data/experiment_cases.json |
| 結果分析 4% | PDF 第 2–3 頁、evidence/results.csv 與 traces.json |
| 技術文件 2% | README、DESIGN、本次三頁 PDF、Podman workflow |

## 公平性及限制

不變：baseline 原始碼、兩版資料、標準函式庫、時間粒度與輸出規格。改變：是否理解 dependencies。8 個新功能案例刻意涵蓋舊版缺陷；8 個對照案例確認原功能。這是診斷集，非獨立盲測，也不是跨學生的成效研究。Before 在擴充的相依要求下失敗，不代表它原本作業 2 的既定目標失敗。

獨立評估器不呼叫 production validator，而由原始資料重新計算區塊、工時與相依順序。非法圖使用固定人工 expected_status。16 例各重跑 5 次，交錯兩版順序；功能通過以五次全部通過計。計時只含 Agent.run，不含啟動容器與 Python，資料很小、時間差易受檔案快取影響，不據此宣稱效能改善。
