# 期末提交步驟

## 1 保存原作業

沿用同一個 GitHub repository。先記下作業 3 成功的 commit 或 Actions 連結。Git 歷史保留先前版本；套件也有 HW2 與 HW3 baseline 及作業 1 原始規劃書。

## 2 更新檔案

把 coursepilot-final 資料夾的內容放在專案根目錄，不要多套一層 coursepilot-final。需要：baseline、data、docs、evidence、tests、tools、web，加上 README.md、Containerfile、requirements.txt、coursepilot.py、service.py、server.py、experiment.py。archive 可一起保存。

GitHub 網頁上傳後，務必點開並確認下列同名檔案已改成期末版：README.md、Containerfile、coursepilot.py。若仍是舊內容，按鉛筆，用本機相對應檔案的完整內容取代。不要只改標題。

另以鉛筆更新 .github/workflows/podman.yml、.containerignore、.gitignore。workflow 第一行應為 CoursePilot Final verification。Containerfile 應包含 COPY web ./web 與 CMD ["python", "server.py"]。

若專案仍有舊 tests/test_agent.py，它可能只是重複作業 2 的測試；可保留，但測試總數會多 10。交付套件本身只包含 test_hw2_regression.py 這一份回歸測試。舊 docs/HW2.md 可以保留作歷史，不要當成期末說明。

## 3 確認容器證據

Actions → CoursePilot Final verification → 最新提交。綠勾後下載 coursepilot-final-evidence。檢查 summary.json 的成功數、tests.txt、http-smoke.json 與 restart.json。紅叉先閱讀第一段錯誤，而不是重跑舊 commit。

## 4 繳交

依課程規範於 12/27 提交 repository 連結，附 docs/Project_Plan_Final.pdf、Technical_Report.pdf、Self_Assessment.pdf，必要時補最新 Actions 成功連結與 artifact。實際繳交系統及截止時間以授課教師公告為準。

## 完成狀態

程式與本機證據由本套件提供；GitHub 發佈、期末版 Podman workflow 綠勾、現場展示與最終繳交仍須實際完成。Self_Assessment 不冒充教師評分或已完成的使用者研究。
