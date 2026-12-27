# CoursePilot 期末專案

單一使用者的課程任務與讀書排程 Agent。沿用作業 2 的目標導向 Agent 與作業 3 的相依任務規劃，期末加入瀏覽器操作、SQLite 長期資料、草稿確認、歷史版本與 CSV 匯出。所有應用服務透過 **Podman** 執行，無 API 金鑰、LLM server 或額外 Python 套件。

## 一、交付與規範對照

| 期末要求 | 檔案 |
|---|---|
| 更新正式專案規劃書 | [Project_Plan_Final.pdf](docs/Project_Plan_Final.pdf) |
| 8–15 頁技術報告 | [Technical_Report.pdf](docs/Technical_Report.pdf) |
| 自我評估報告 | [Self_Assessment.pdf](docs/Self_Assessment.pdf) |
| 原始碼與工具 | coursepilot.py、service.py、server.py、web/、baseline/ |
| 測試集與前後比較 | data/experiment_cases.json、tests/、experiment.py |
| 實測結果與追蹤 | evidence/test-results.csv、evidence/comparison/、evidence/http-smoke.json |
| Podman 與重現 | Containerfile、.github/workflows/podman.yml |
| 需求與實作一致性 | [需求及規範對照](docs/TRACEABILITY.md) |
| 展示及提交 | [DEMO.md](docs/DEMO.md)、[SUBMISSION.md](docs/SUBMISSION.md) |

原始規劃的 PDF 自動擷取、RAG 問答與 LLM 自動拆解未實作。本次正式範圍是「使用者確認資料後的課程任務規劃」。任務來源由使用者填寫，不代表系統已讀取或查證原文件。詳見正式規劃書的範圍變更。

## 二、系統需求與安裝

- 正式展示：Podman、可用的 Podman machine（Windows／macOS）、瀏覽器、8765 連接埠。初次建置需能下載 docker.io 的 Python 3.12 slim 映像。
- 本機開發：Python 3.12，標準函式庫即可。不需 pip install；requirements.txt 說明零外部應用依賴。重製 PDF 才需要 reportlab、Pillow 與中文字型。
- 單一使用者本機模式，不支援公開網路或多帳號。請按下面的 127.0.0.1 對外綁定方式執行。

Windows／macOS 首次使用且尚未建立 machine：

```text
podman machine init --now
```

若已建立但停止，改用 `podman machine start`。Linux 可直接執行以下建置。

## 三、建置與啟動

在含 Containerfile 的根目錄執行：

```text
podman build --format docker -t coursepilot:final .
podman volume create coursepilot-state
podman run -d --name coursepilot-final -p 127.0.0.1:8765:8765 -v coursepilot-state:/state coursepilot:final
```

打開 **http://127.0.0.1:8765**。預期看到「CoursePilot 課程任務規劃」；第一次啟動是空工作區，不會自動載入或假造使用者資料。

- 停止：`podman stop coursepilot-final`
- 再啟動：`podman start coursepilot-final`
- 只移除已停止的容器：`podman rm coursepilot-final`。named volume 仍保留，下一次可重新 run 掛載。
- 升級映像後，先停止並移除舊容器、重新 build/run，沿用相同 volume。不要移除 coursepilot-state volume，除非確定要永久刪除資料。

可調整的環境變數：

| 名稱 | 預設 | 說明 |
|---|---|---|
| COURSEPILOT_DB | 容器 /state/coursepilot.sqlite3；本機 var/coursepilot.sqlite3 | 資料庫路徑 |
| COURSEPILOT_HOST | 容器 0.0.0.0；本機 127.0.0.1 | 容器內需接受映射連線；主機仍僅發佈 127.0.0.1 |

請維持主機與容器同為 8765。Host 檢查只接受 localhost 或 127.0.0.1 及伺服器埠號；不同映射埠會被拒絕。無必要環境變數或秘密值。

本機開發替代方式（正式繳交仍須提供 Podman 成功證據）：

```text
python -X utf8 server.py
```

用 Ctrl+C 停止。本機與容器資料庫分開，不會自動同步。

## 四、操作

1. 新增任務名稱、截止、估計分鐘、來源與前置任務 ID。期限可留空，但正式排程前需補齊。時間採 +08:00，對齊整點／半點。
2. 新增可用時段，先扣除上課、社團與打工時間。一次規劃的時段總範圍最多七天。
3. 按「產生排程草稿」，檢視每日區塊、未排入工時與工具追蹤。
4. 按「確認並保存這份計畫」，再下載 CSV；未確認草稿不會列入已確認歷史。
5. 標記任務完成或調整時段後重新產生草稿；舊草稿不得用於已變更資料。歷史版本保留原快照。
6. 「下載工作區 JSON」備份任務與時段。匯入前可選 data/dependency.json（成功相依範例）、data/unknown.json（期限不明）或 data/short.json（時間不足），再按「確認匯入並取代工作區」。

匯入會取代工作區，歷史仍保留。匯入上限 1 MB。只接受結構化 JSON，不接受 PDF 或其他文件；範例日期固定於 2026 年，不會依實際今日自動變更。若要真實使用，請修改日期。

修改／刪除任務若導致相依 ID 不存在、循環或 done 狀態矛盾，系統會拒絕保存。請先修改相依任務，或將其改回待處理，再更新前置任務。

## 五、CLI、測試與實驗

容器預設啟動網頁服務，也可改執行 CLI：

```text
podman run --rm --network none coursepilot:final python coursepilot.py plan --case dependency
podman run --rm --network none coursepilot:final python -m unittest discover -s tests -v
podman run --rm --network none coursepilot:final python experiment.py --output /tmp/comparison
```

本機：

```text
python -X utf8 tools/run_tests.py
python -X utf8 experiment.py --output evidence/comparison
python -X utf8 tools/verify_submission.py
```

預期：36 項 unittest 通過；固定 16 例比較為 Before 9/16、Final 16/16，兩版各 5 次共 160 次。對照組 8/8 皆通過。這是針對相依規劃的診斷案例，不能推論所有任務或學習成效。結果包含正確拒絕非法資料及補件要求。

工作流程名稱 **CoursePilot Final verification**，在 GitHub Actions 建置 Podman、執行測試、實驗、HTTP 整合及容器重啟保存檢查，上傳 artifact **coursepilot-final-evidence**。以最新提交綠勾為準；本機 evidence 是 Python 結果，不能代替本次期末容器驗證。作業 3 曾由使用者確認通過 CI，期末新增功能仍須重新驗證。

## 六、備份與除錯

- 埠被占用或容器名稱重複：用 `podman ps -a` 確認現有容器；通常用 start 即可，不要重複 run。
- 讀不到 baseline、experiment.py、web：檔案須與 Containerfile 在同一根目錄。先跑 tools/verify_submission.py 或看 CI 的檢查結果。
- 409：另一分頁已更新，或草稿過期；重新載入並產生新草稿，勿重複提交舊 revision。
- 400：查看錯誤提示與 trace；檢查日期、半小時、ID、循環、完成狀態。
- insufficient：目前方法未排完，不等於證明數學上不可行。增加期限前時段或調整工作量。
- 資料庫權限錯誤：確認 volume 掛載於 /state，檢查 `podman logs coursepilot-final`。
- 正在使用的 SQLite 不宜直接複製；先停容器後備份 volume 內檔案。網頁 JSON 備份只含工作區，不含歷史，完整歷史需備份資料庫。
- 不會連線教務系統、不會自動繳作業、不會修改原始來源文件。
