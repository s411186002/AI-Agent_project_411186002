# CoursePilot 作業 3：相依任務的狀態管理與排程實驗

延續作業 2 的單一、目標導向 Agent。新增 dependencies 欄位，讓「先讀資料再寫報告」成為可執行且可檢查的限制；保留原始作業 2 程式作為 Before。這一版仍使用 Agent Logic，不使用 LLM、ReAct、RAG 或外部 API，無需金鑰。課程第 7 節允許依需求選擇 Planning／State Management 等技術。

## 一、閱讀與展示順序

1. 閱讀 [三頁實驗報告](docs/CoursePilot_HW3_Report.pdf)。
2. 檢查 [資料集](data/experiment_cases.json)及 [逐案 Before / After 結果](evidence/results.csv)。
3. 用下方指令展示依賴案例，讀取 [執行追蹤](evidence/dependency-demo.json)。
4. 重跑全部測試與實驗，檢查摘要是否為 Before 9/16、After 16/16。

本機實際測量：16 個診斷案例，各版本各重跑 5 次，共 160 次 Agent 執行；Before 9/16（56.25%），After 16/16（100%）。8 個無相依功能對照案例均通過。另有 16 項 unittest 通過（包含沿用作業 2 的 10 項）。結果是功能正確性檢查，不表示所有一般情境都達到 100%。

## 二、用 Podman 執行

Windows／macOS 需先安裝 Podman 並啟動 machine，Linux 可直接使用。尚未建立 VM 時執行 `podman machine init --now`；已有但停止則執行 `podman machine start`。首次建置需網路下載 Python 基底映像；執行與實驗不需網路。所有 Agent、工具與實驗均在容器內執行。

在本目錄執行：

```text
podman build -t coursepilot:hw3 .
podman run --rm --network none coursepilot:hw3 plan --case dependency
podman run --rm --network none --entrypoint python coursepilot:hw3 -m unittest discover -s tests -v
podman run --rm --network none --entrypoint python coursepilot:hw3 experiment.py --output /tmp/results
```

最後一條會顯示實驗摘要；容器刪除後不保留結果檔。要保存容器的 CSV、完整 trace 與 summary，Linux Bash 可使用：

```bash
mkdir -p evidence-ci
podman run --rm --network none --user 0:0 -v "$PWD/evidence-ci:/results:Z" --entrypoint python coursepilot:hw3 experiment.py --output /results
```

GitHub Actions 已包含保存與上傳結果的步驟，Windows 使用者可直接利用 CI，避免處理掛載路徑。

## 三、本機開發及自訂輸入

Python 3.12，執行程式與測試只用標準函式庫，不必 pip install。無必要環境變數；Windows 終端可加 `-X utf8` 防止中文顯示亂碼。

```text
python -X utf8 coursepilot.py plan --case dependency
python -X utf8 coursepilot.py tasks --case success
python -X utf8 coursepilot.py replan --file data/changed.json
python -X utf8 -m unittest discover -s tests -v
python -X utf8 experiment.py --output evidence
```

Before 單獨演示：`python -X utf8 baseline/coursepilot_hw2.py plan --file data/dependency.json`。它會先排 A_report，After 則先排 Z_read。Before 程式保持原樣，沒有加入對新欄位的理解。

複製 data/dependency.json，新增或修改任務的 `dependencies: ["前置任務ID"]`。可以省略或使用空陣列。每項前置任務必須存在；循環、重複 ID、完成狀態矛盾會回傳 data_error。已完成前置任務視為規劃開始前完成。未知期限回傳 needs_deadline；空時段回傳 needs_windows；容量不足回傳 insufficient，不捏造可行計畫。

輸出保留 trace、狀態、來源與合法的 30 分鐘區塊。時區固定 +08:00，輸入對齊半小時，最多 100 項任務及七天內時段。必須先從可用時段扣除固定活動。本版只按整項任務 done／pending 重新規劃，不提供部分進度、長期資料庫或保存計畫。

## 四、程式與實驗檔案

- `baseline/coursepilot_hw2.py`：未修改的作業 2 基準，SHA-256 記錄於 evidence/summary.json。
- `coursepilot.py`：相依圖檢查、動態 ready 狀態、期限向前傳遞與相依驗證。
- `data/experiment_cases.json`：固定 16 個案例，人工指定預期狀態；不在實驗時重新產生。
- `make_dataset.py`：資料集的可重現建置原稿。
- `experiment.py`：Before／After 配對評估，獨立輸出檢查器，計時、工具次數與 CSV。
- `evidence/`：本機真實結果；`summary.json` 含環境及 SHA-256，`traces.json` 含全部 160 次追蹤。
- `tests/`：回歸、相依、反例與驗證器測試。
- `docs/`：報告及設計說明。

## 五、GitHub 上傳與繳交

沿用原本 repository，不需另建專案。將此資料夾的「內容」更新至 repository 根目錄，保留 baseline、data、tests、docs、evidence 與新版本檔案。先保存舊作業 2（Git 歷史或原本提交連結），不要刪除其紀錄。

用網頁上傳時，請將 `.github/workflows/podman.yml` 的內容以鉛筆編輯更新，並補上 `.containerignore`、`.gitignore`；點號檔案若不能拖曳，可用 Create new file。原有 HW2 workflow 同路徑會被更新為 HW3；新流程叫 **Podman HW3 experiment**。成功後下載 artifact **hw3-podman-experiment** 留存，將 repository 連結、這份 PDF 與 Actions 執行連結依課程管道於 **12/6** 提交。

目前本機沒有可用 Podman；本機結果來自 Python，不是容器結果。GitHub 新版 workflow 尚未執行，須看到最新提交的綠勾才算完成容器驗證。CI 內會實際建置並重跑測試、比較實驗；環境不同時延遲數字會不同，但預期成功數一致。

## 六、除錯

- data_error：看 trace 中 error，確認相依 ID、循環、狀態及日期格式。
- insufficient：查看 remaining_minutes；未排任務可等待前置任務完成，請增加期限前時段或調整工時。
- 容器建置失敗：查看 Actions 的 Test and compare inside Podman；確認檔案在根目錄而非多套一層資料夾。
- 不需強行加入 LLM。此階段驗證的是規劃與狀態管理；自然語言與 RAG 可在期末視需求追加。
