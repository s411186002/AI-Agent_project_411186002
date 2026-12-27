"""Create the three final A4 PDF deliverables (reportlab + Pillow, Windows fonts)."""
import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, Image as PDFImage

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
pdfmetrics.registerFont(TTFont("TC", "C:/Windows/Fonts/msjh.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("TCB", "C:/Windows/Fonts/msjhbd.ttc", subfontIndex=0))
BODY = ParagraphStyle("body", fontName="TC",fontSize=11,leading=18,spaceAfter=9,wordWrap="CJK")
HEAD = ParagraphStyle("head",parent=BODY,fontName="TCB",fontSize=14,leading=22,spaceBefore=9,spaceAfter=9)
TITLE = ParagraphStyle("title",parent=HEAD,fontSize=22,leading=31,spaceAfter=14)
SMALL = ParagraphStyle("small",parent=BODY,fontSize=9.5,leading=14,spaceAfter=3)
SUMMARY = json.loads((ROOT/"evidence/comparison/summary.json").read_text(encoding="utf-8"))


class Report:
    def __init__(self, filename, label):
        self.filename,self.label,self.items=filename,label,[]
    def p(self,text):
        self.items.append(Paragraph(escape(text),BODY))
    def h(self,text):
        self.items.append(Paragraph(escape(text),HEAD))
    def title(self,text):
        self.items.append(Paragraph(escape(text),TITLE))
    def page(self):
        self.items.append(PageBreak())
    def table(self,headers,rows,widths=None):
        if widths is None: widths=[505/len(headers)]*len(headers)
        data=[[Paragraph(escape(str(x)),SMALL) for x in row] for row in [headers,*rows]]
        t=Table(data,colWidths=widths,repeatRows=1,hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#DCE6F1")),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F4F6F8")]),
            ("GRID",(0,0),(-1,-1),.4,colors.HexColor("#D9D9D9")),
            ("VALIGN",(0,0),(-1,-1),"TOP"),
            ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
        ]))
        self.items.extend([t,Spacer(1,9)])
    def graph(self):
        self.items.append(PDFImage(str(DOCS/"architecture.png"),width=505,height=303))
        self.items.append(Paragraph("圖 1　CoursePilot 元件與 Podman 部署邊界",SMALL))
    def finish(self):
        def footer(canvas,doc):
            canvas.setFont("TC",9)
            canvas.drawCentredString(A4[0]/2,24,f"{self.label}　{doc.page}")
        doc=SimpleDocTemplate(str(DOCS/self.filename),pagesize=A4,leftMargin=45,rightMargin=45,
            topMargin=38,bottomMargin=42,title=self.label,author="")
        doc.build(self.items,onFirstPage=footer,onLaterPages=footer)


im=Image.new("RGB",(1600,960),"white");d=ImageDraw.Draw(im)
f=ImageFont.truetype("C:/Windows/Fonts/msjh.ttc",30)
def box(x,y,w,h,text):
    d.rounded_rectangle((x,y,x+w,y+h),12,fill="#EAF0F6",outline="#50677E",width=3)
    lines=text.split("\n")
    for i,line in enumerate(lines):
        b=d.textbbox((0,0),line,font=f)
        d.text((x+(w-b[2])/2,y+(h-len(lines)*38)/2+i*38),line,font=f,fill="black")
def arrow(a,b):
    import math
    d.line((a,b),fill="#445B70",width=4)
    angle=math.atan2(b[1]-a[1],b[0]-a[0]);n=17
    d.polygon([b,(b[0]-n*math.cos(angle-.5),b[1]-n*math.sin(angle-.5)),
               (b[0]-n*math.cos(angle+.5),b[1]-n*math.sin(angle+.5))],fill="#445B70")
box(540,10,520,100,"主機瀏覽器\n127.0.0.1:8765")
d.rounded_rectangle((30,155,1570,925),18,outline="#7E91A1",width=3)
d.text((55,172),"Podman 單一應用容器",font=f,fill="black")
box(80,260,370,120,"web 介面\n任務 時段 草稿 歷史")
box(610,260,380,120,"server HTTP API\nservice 工作區與版本")
box(1160,260,340,120,"持久化 volume\nSQLite 狀態與快照")
box(610,490,380,115,"Goal-based Agent\n狀態判斷與工具路由")
box(95,740,365,110,"load_case\n格式與相依圖檢查")
box(610,740,380,110,"build_schedule\n相依狀態與期限規劃")
box(1160,740,340,110,"validate_schedule\n硬限制及相依順序")
for a,b in [((800,110),(800,260)),((450,320),(610,320)),((990,320),(1160,320)),
            ((800,380),(800,490)),((610,550),(275,740)),((800,605),(800,740)),((990,550),(1330,740))]:arrow(a,b)
im.save(DOCS/"architecture.png")

TECH=[
 ("LLM","否","Not Applicable；輸入已確認，精確規劃以程式邏輯執行，無模型或 API 金鑰。"),
 ("Memory","是","SQLite 保存工作區、revision、草稿快照及已確認歷史；非模型對話記憶。"),
 ("Tool","是","真實讀檔、排程、驗證、交易保存與 CSV 匯出。"),
 ("ReAct","否","採有界目標導向狀態流程；不輸出或模擬模型思考。"),
 ("Self-Reflection","否","使用獨立限制檢查；不是模型自我反思或自動修正迴圈。"),
 ("RAG","否","Not Applicable；沒有文件語意檢索與問答，來源欄位人工填入。"),
 ("Multi-Agent","否","單一 Agent 已能協調固定工具，減少個人維運負擔。"),
 ("Guardrails","是","輸入驗證、相依檢查、token/Host、revision、防止未確認匯出。"),
]

PLAN_ROWS=[
 ("FR-01","調整","已確認資料 JSON 匯入；不提供 PDF 自動解析。"),
 ("FR-02","調整","人工輸入任務與來源；不自動擷取或查證文件。"),
 ("FR-03","完成","任務新增、修改、刪除與 done/pending 切換。"),
 ("FR-04","完成","可用時段設定；固定活動需使用者先扣除。"),
 ("FR-05","延後","文件問答與 RAG 不在期末實作範圍。"),
 ("FR-06","部分","半小時區塊拆分；語意子任務與相依由使用者建立。"),
 ("FR-07","完成","依期限、時段與相依關係規劃及驗證。"),
 ("FR-08","完成","按整項完成狀態重新規劃；無百分比進度。"),
 ("FR-09","完成","非法輸入、資訊不足與未排入工時回報。"),
 ("FR-10","完成","工具追蹤、確認後匯出及歷史快照。"),
]

p=Report("Project_Plan_Final.pdf","CoursePilot 正式專案規劃書")
p.title("CoursePilot 正式專案規劃書")
p.p("期末整合版 1.0　個人專案")
p.h("1 專案概述")
p.p("專案名稱為 CoursePilot 課程任務與讀書排程 Agent。目的在讓大學生將已確認的課程工作與時間限制轉成可檢查的計畫，並於進度變動後重新安排。")
p.p("本專案延續作業 1 的課程時間管理問題、作業 2 的工具流程、作業 3 的相依任務排程，期末新增瀏覽器操作、SQLite 保存、人工確認與歷史匯出。")
p.h("2 問題描述")
p.p("多門課的期限、工時及前置工作容易混在一起。只有待辦清單不足以回答何時做、做多少、先做什麼；不檢查相依關係的計畫可能先寫報告再讀資料。")
p.p("本系統聚焦於使用者確認資訊之後的規劃，解決時間衝突、前置順序、進度改變後重排與計畫可追溯性。以診斷案例驗證行為，不宣稱提高成績。")
p.h("3 目標族群")
p.table(["使用者","主要需求"],[
 ("同時修多門課的大學生","集中管理任務、期限與每週計畫。"),
 ("兼顧社團或打工的學生","在真正可用時段中安排，時間不足時取得明確提醒。"),
 ("需要更新進度的學生","保留已完成工作與歷史版本，重新規劃未完成事項。")],[175,330])
p.p("部署以單一使用者的本機工作區為前提，沒有多帳號權限、雲端同步或教務系統登入。")
p.page()
p.h("4 使用情境")
p.p("學生先將資料庫作業的閱讀與報告分別建立任務，指定報告以前置閱讀為條件，填入課綱來源及期限。接著輸入已扣除打工的可用時段，請 Agent 產生草稿。")
p.p("Agent 依已完成狀態與期限安排，通過驗證才顯示計畫。學生查看區塊與未排入工時後確認；完成閱讀後標為 done，再產生新草稿。先前已確認版本留在歷史中。")
p.h("5 專案目標")
p.p("提供可操作、可保存、可匯出的學習規劃原型；避免衝突與前置順序錯誤；正確處理未知期限及容量不足；保留工具觀察、測試資料與可重現的執行方式。")
p.h("6 功能需求與交付範圍")
p.table(["編號","狀態","期末行為"],PLAN_ROWS,[65,55,385])
p.p("原自動擷取及 RAG 範圍調整為人工確認輸入，避免以未實作能力作為交付。原 FR 編號保留，方便與作業 1 比對。")
p.page()
p.h("7 非功能性需求")
p.table(["面向","正式需求與驗證方式"],[
 ("反應時間","本機小型案例以毫秒級完成核心規劃；不承諾跨硬體 P95 SLA。報告記錄實測環境與範圍。"),
 ("可靠度","先檢查再保存，交易失敗回滾；revision 攔截過期資料及草稿；重複確認不重複新增。"),
 ("安全性","本機綁定、Host/token、1 MB 輸入上限、無任意 Shell／SQL 工具；CSV 使用者欄位避免公式解讀。"),
 ("部署","Podman 單一容器與 named volume；應用、工具、測試均容器化，健康檢查與 CI。"),
 ("可用性","繁體中文、分區表單、錯誤提示、先預覽再確認。未進行正式使用者研究。"),
 ("資料保存","SQLite 保存任務、時段與計畫快照；備份工作區 JSON，完整歷史另備份資料庫。")],[100,405])
p.h("8 Agent 執行需求")
p.p("目的：協調已確認任務、相依狀態與可用時段，產生合法候選並等待確認。輸入：goal、任務與時段；輸出：狀態、區塊、未排分鐘、trace。")
p.p("運作環境：Python 3.12、Podman、瀏覽器，無外部服務。工具：資料讀取、排程、驗證、交易保存及匯出。短期記憶為當次狀態與 trace；長期資料為 SQLite。領域知識限定期限、工時與前置關係。")
p.p("未知日期不猜測，循環關係不排程，時間不足只回報目前方法未完成的工作。")
p.page()
p.h("9 Agent 與系統架構")
p.graph()
p.p("Agent 核心沿用作業 3。Web 與 API 提供資料管理，service 協調草稿、確認與持久化，並不取代排程 Agent。SQLite 存在 volume 中，使容器重啟後可保留資料。")
p.h("10 技術選用")
p.table(["技術","選用與理由"],[
 ("Python 3.12","標準函式庫即可執行、測試；不需 pip 安裝。"),
 ("Framework","使用自訂目標導向 Agent 類別；目前流程有限，不額外引入 LangGraph。"),
 ("前端與 API","原生 HTML/CSS/JavaScript 與 http.server，降低個人部署依賴。"),
 ("Memory","sqlite3 交易、revision 與不可變快照。"),
 ("LLM／RAG","未使用；人工確認資料後的規劃可由程式精確檢查。"),
 ("Podman","一個服務容器與一個資料 volume，減少維運成本。")],[110,395])
p.page()
p.h("11 開發規劃與完成狀態")
p.table(["階段","成果","狀態"],[
 ("作業 1","問題、需求、架構與初期技術規劃","原始文件保留"),
 ("作業 2","可執行工具 Agent 與失敗案例","baseline 原碼保留"),
 ("作業 3","相依圖、狀態排程與 16 案比較","延續核心"),
 ("期末整合","介面、SQLite、確認、歷史及匯出","本機完成"),
 ("期末驗證","36 測試、HTTP、瀏覽器與 PDF 版面","本機完成"),
 ("提交","GitHub 更新、期末 Podman CI、展示","待實際上傳及確認")],[90,320,95])
p.h("12 評估規劃與證據")
p.p("沿用 16 個人工診斷案例，固定比較 HW2 baseline 與期末相依核心，每版五次共 160 次。獨立檢查器重算工時、時段、期限與前置順序；非法輸入的正確拒絕也算成功。")
p.p("另有 36 項 unittest，包含原有回歸、相依功能與 20 項服務／HTTP 測試；測試涵蓋持久化、過期 revision、重複確認、來源、CSV、token、Host 與 API 流程。")
p.p("目前診斷結果為 9/16 提升至 16/16；對照組均 8/8。CSV 與逐次追蹤在 evidence/comparison；JSON 與測試日誌在 evidence。這是診斷集，不是盲測泛化結論。")
p.p("GitHub workflow 另外執行 Podman 建置、HTTP 流程與容器重啟後保存檢查。期末新增版本的容器結果尚待使用者上傳執行。")
p.page()
p.h("13 風險與限制")
p.table(["限制","對應措施及後續"],[
 ("人工輸入可能有誤","保留來源、支援修改；來源未經文件查證，學生仍須核對。"),
 ("工時估計不準","由使用者調整；不保證真實工作能在預估內完成。"),
 ("啟發式不保證找到存在的解","只稱未排入，不宣稱已證明不可行；可追加限制求解器比較。"),
 ("固定資料與小樣本","範例日期固定，未採保留盲測；期末後可加入真實課程與新案例。"),
 ("單人本機模式","不公開部署；沒有身分驗證、多租戶或網際網路級防護。"),
 ("持久化不等於備份","JSON 僅備份工作區；完整歷史停機備份 SQLite，勿刪 named volume。")],[155,350])
p.h("範圍變更與需求一致性")
p.p("保留原專案的任務時間管理目的，調整資料進入方式與技術組合。初期提案的 Ollama、LangGraph、Chroma 與自動文件問答未使用；期末以明確的 Agent Logic、工具、Memory 與 Guardrails 完成可驗證閉環。")
p.p("已交付能力在 docs/TRACEABILITY.md 對應原 FR；未交付項目明列延後，不以測試成功掩蓋功能缺口。下一步優先驗證更多排程情境，再視使用者需求評估文件擷取及自然語言介面。")
p.p("依據：課程規範第 5.3、8.1–8.6 節及第 11 節；CoursePilot 作業 1 文件與作業 2、3 原始碼。")
p.finish()

t=Report("Technical_Report.pdf","CoursePilot 期末技術報告")
t.title("CoursePilot 期末技術報告")
t.p("個人專案整合版 1.0")
t.h("1 系統概述")
t.p("CoursePilot 是一個目標導向、以狀態決策的課程任務排程 Agent。使用者提供已確認任務與可用時段，Agent 透過真實工具完成資料檢查、相依規劃及限制驗證，再由使用者確認保存。")
t.p("本版將作業 3 的 CLI 原型擴充為可長期使用的本機介面，增加 SQLite 工作區、草稿、確認及歷史匯出。核心無外部網路需求；第一次下載容器基底映像仍需網路。")
t.h("與前三次成果的關係")
t.table(["階段","保留與整合"],[
 ("作業 1","沿用學生時間管理問題及 FR 編號，正式規劃書明列範圍調整。"),
 ("作業 2","baseline/coursepilot_hw2.py 未修改，作為比較基準。"),
 ("作業 3","相依圖、ready 狀態及獨立驗證；原碼另存 baseline/coursepilot_hw3.py。"),
 ("期末","新增 Web、HTTP、SQLite、版本確認與 CSV；補強候選格式檢查。")],[80,425])
t.h("交付與能力邊界")
t.p("期末套件包含 6 頁正式規劃書、本 10 頁技術報告、2 頁自我評估、原始碼、測試集與證據。PDF 擷取、RAG 問答及模型自動拆解尚未實作。來源欄位是人工紀錄，不代表系統讀取了原文件。")
t.p("單機單人是明確的使用前提。這份文件不將課程作業 3 已通過的 CI 視為期末新增功能也已通過容器驗證；新版需另執行 Final workflow。")
t.page()
t.h("2 系統架構")
t.graph()
t.p("主機只發佈 127.0.0.1:8765，容器內 HTTP 綁定 0.0.0.0:8765。server 提供固定靜態資源與 API，service 管理 SQLite，Agent 處理規劃。持久化檔案存於 /state volume。")
t.h("3 元件架構")
t.table(["元件","主要責任"],[
 ("web/index.html、app.js","表單、清單、匯入、預覽、確認與歷史；輸出使用 textContent。"),
 ("server.py","路由、Host/token、輸入大小、HTTP 狀態、下載。"),
 ("service.py","工作區 revision、草稿快照、確認交易、歷史及 CSV。"),
 ("coursepilot.py","沿用 HW3 Agent.run，替換相依工具；限制候選格式。"),
 ("baseline/","HW2 可重現基準、HW3 歷史原碼。"),
 ("experiment.py、tests/","獨立檢查器、配對實驗與 36 項測試。")],[165,340])
t.page()
t.h("4 Agent 工作流")
t.p("第一步讀取目前資料，驗證原有欄位、期限與時段；第二步檢查相依 ID、重複與循環，將已完成前置條件視為規劃前滿足；第三步依 goal 與目前狀態決定查詢、補件或排程。")
t.p("排程採 30 分鐘區塊。先將後續任務的較早期限傳遞給前置任務，再逐時段選取尚有剩餘工時、前置已全部完成且未逾期的 ready 任務。候選排序為傳遞後期限、自身期限、ID。")
t.p("獨立 production validator 重算限制；候選格式或硬限制不符時拒絕。所有工作已配置才回 ok，剩餘工時不為零回 insufficient。資訊不足時不創造期限。")
t.table(["狀態","含義及處理"],[
 ("ok","全部待辦完成配置；可建立草稿並等待確認。"),
 ("insufficient","合法部分計畫；列出未排分鐘，允許使用者檢視後確認。"),
 ("needs_deadline／needs_windows","要求補齊期限或可用時段；不建立可確認草稿。"),
 ("no_pending","沒有待辦；不建立空的正式計畫。"),
 ("data_error／invalid_schedule","非法資料或候選錯誤；停止並保留觀察。")],[195,310])
t.h("5 Agent 邏輯與追蹤")
t.p("沒有文字 Prompt 或 LLM 參數。決策理由是程式固定說明，trace 依序保存 user_input、decision、tool_call、observation、result。這些是可觀察的執行事件，非模型隱藏推理，也不稱為 ReAct。")
t.p("整個流程沒有無限 Agent loop：至多資料、排程、驗證三次工具呼叫；相依圖 DFS 最多 100 任務，時段總範圍最多七天。")
t.page()
t.h("6 LLM 設定與技術選擇")
t.p("LLM 設定為 Not Applicable：未連接模型、未使用 API、無溫度、token 或模型記憶設定。作業 2 起即使用課程允許的 Goal-Based／State-Based Agent Logic，期末不為增加技術數量而改用模型。")
t.table(["技術","使用","選擇理由"],TECH,[95,40,370])
t.h("7 RAG 設計")
t.p("Not Applicable。使用者透過表單或 JSON 輸入已確認資料；系統沒有 embedding、向量索引、檢索或文件問答。保留來源欄位是追溯人工輸入，不是引用驗證。")
t.p("原規劃中的 LangGraph、FastAPI、Streamlit、Chroma 改為 Python 標準函式庫及原生前端，以減少個人依賴。正式規劃書已同步，不宣稱完成原本所有功能。")
t.page()
t.h("8 Tool 設計")
t.table(["工具","輸入與輸出","錯誤處理"],[
 ("load_case","JSON 路徑 → 任務與時段、有效相依","型別、日期、工時、ID、循環與狀態錯誤拒絕。"),
 ("build_schedule","pending 任務、時段 → 區塊清單","無法排完時保留部分，不逾期補排。"),
 ("validate_schedule","任務、時段、候選 → valid/errors/remaining","格式、重疊、期限、工時及前置未滿足則拒絕。"),
 ("Store.save","revision、原始資料 → 新工作區","先驗證；交易與 revision 檢查避免覆蓋新資料。"),
 ("Store.preview","當前工作區 → 草稿 ID、結果","只有 ok 或 insufficient 保存草稿，不直接確認。"),
 ("Store.confirm","草稿 ID → 已確認快照","過期 revision 拒絕；重複確認不增加版本。"),
 ("Store.export_csv","已確認 ID → UTF-8 CSV","未確認拒絕，使用者欄位的公式起始字元加引號。")],[100,215,190])
t.h("介面與欄位")
t.p("每筆任務至少含 id、title、source、status、minutes、due；dependencies 可省略。due 可為 null，排程前再要求確認。minutes 必須為 30 至 10080 的 30 倍數；status 是 pending 或 done。")
t.p("windows 是 start/end 陣列，固定 +08:00 且整點或半點，結束需晚於開始。重疊可用時段去重；固定活動由使用者先扣除。done 代表整項完成，不支援部分完成百分比。")
t.p("UI 將每次任務或時段修改送往工作區 API，由後端驗證；匯入 JSON 是明確取代工作區的動作，不清除已確認歷史。")
t.page()
t.h("9 Memory 設計與持久化")
t.table(["資料表","欄位與語意"],[
 ("state","唯一 id=1；revision 整數；data 為原始任務與時段 JSON。"),
 ("plans","隨機 id、對應 revision、snapshot、result、confirmed、created_at。"),
 ("短期狀態","當次 Agent trace、remaining 與 ready；執行結束後只在草稿結果保留。")],[100,405])
t.p("save 使用 BEGIN IMMEDIATE 與 WHERE revision=?；若版本不符回 409，不覆蓋。驗證失敗在寫入前停止。SQLite 連線在每次交易後關閉。")
t.p("preview 讀取一份資料快照後規劃，再保存草稿；若同時另一分頁修改資料，confirm 會比較 revision 並拒絕過期草稿。相同草稿重複確認只設定同一列，具冪等性。")
t.p("歷史版本帶原始 snapshot 與結果，不隨工作區修改而更新。列表最多顯示最近 100 個已確認版本；資料表本身仍保存其他版本。草稿目前不自動清理，長期使用可增加保留政策。")
t.h("HTTP API")
t.table(["路徑","用途"],[
 ("GET /api/state","取得 revision、data 與頁面請求 token。"),
 ("POST /api/state","以 revision 檢查更新工作區。"),
 ("POST /api/preview、/api/confirm","產生草稿或確認指定 ID。"),
 ("GET /api/history、/api/plan?id=…","歷史列表、指定版本細節。"),
 ("GET /api/export?id=…、/health","確認後 CSV、健康檢查。")],[240,265])
t.page()
t.h("10 錯誤狀況處理與安全邊界")
t.table(["情境","系統行為","使用者處理"],[
 ("期限為空","needs_deadline，不建立草稿","核對課程公告再補期限。"),
 ("依賴不存在或循環","拒絕保存／CLI data_error","修正 ID 或拆除循環。"),
 ("期限前容量不足","顯示部分區塊與未排分鐘","增加期限前時段或改估計。"),
 ("草稿後修改狀態","確認時 409","重載、重新產生草稿。"),
 ("另一分頁先儲存","工作區 revision 衝突","重載，不重送過期版本。"),
 ("未確認就匯出","400，不提供 CSV","先檢視並確認。"),
 ("外來 Host／缺 token","403","使用本機網址，重新載入。"),
 ("JSON 壞格式／過大","400／413","檢查格式與 1 MB 上限。")],[155,175,175])
t.p("SQL 全部使用參數綁定；靜態路由為白名單，不能任意讀檔。前端以 textContent 呈現使用者文字。沒有跨來源允許標頭；頁面使用 token 與 Host 限制修改請求，另設 CSP。")
t.p("這些措施不代表能公開部署。http.server 是單機教學原型，沒有登入、HTTPS、多人權限或網際網路級限流。命令只發佈 127.0.0.1，資料庫不放進提交套件。")
t.p("若應用或資料庫發生非預期例外，回 500 通用提示；不向使用者回傳堆疊或本機絕對路徑。可由健康狀態與容器日誌協助除錯。")
t.page()
t.h("11 評估方式與診斷案例")
t.p("固定 16 例，兩版本各五次，交錯執行，共 160 次。Before 是未修改的 HW2，After 是期末相依核心；HW3 與期末使用相同規劃策略，新增介面另測。不是將介面改善混入規劃成功率。")
records=list(csv.DictReader((ROOT/"evidence/comparison/results.csv").open(encoding="utf-8-sig")))
labels=["同期限反向 ID","前置期限較晚","三段相依鏈","菱形相依","前置已完成","循環","缺失前置","完成狀態矛盾",
        "基本排程","大型任務拆分","全部完成","期限不明","沒有時段","容量不足","重疊去重","非法工時"]
t.table(["案例與輸入重點","預期狀態","Before","Final"],[
 (records[i*2]["case"].split("_")[0]+" "+label,records[i*2]["expected"],
  "Pass" if records[i*2]["pass_all"]=="True" else "Fail",
  "Pass" if records[i*2+1]["pass_all"]=="True" else "Fail") for i,label in enumerate(labels)],
 [190,175,70,70])
t.p("判定：狀態符合人工預期，且獨立 evaluator 重算工時、時段、期限與前置順序。五次全部成功才計該案例通過。正確拒絕或補件也算成功。")
t.p("Before 9/16，Final 16/16；8 例對照均通過。這些新功能診斷例刻意暴露舊版缺口，未採盲測，不能推論普遍成功率。")
t.page()
t.h("12 系統效能與服務測試")
b,a=SUMMARY["before"],SUMMARY["after"]
t.p(f"本次 Python 3.12.16、Windows 11 實測，平均 Agent.run 延遲 Before {b['mean_ms']:.3f} ms、Final {a['mean_ms']:.3f} ms；平均工具呼叫 2.500 與 2.125。計時包含小檔讀取，不含 Python／容器啟動，不代表硬體無關效能。工具次數降低主要是非法相依提前停止。")
integration=[
 ("S01–S03","重啟 Store、舊 revision、非法資料回滾","資料保留／衝突／不變更"),
 ("S04–S06","草稿不進歷史、重複確認、進度更新","草稿隔離／只有一版／拒絕舊稿"),
 ("S07–S09","歷史快照、未確認 CSV、公式字元","快照不變／拒絕／安全輸出"),
 ("S10–S12","部分計畫、空工作區、未知期限","保留未排分鐘／無草稿／補件"),
 ("H01–H04","健康、資源、外來 Host、缺 token","200／正確資源／403／403"),
 ("H05–H08","過大、壞 JSON、未知路由、完整流程","413／400／404／成功匯出"),
]
t.table(["測試組","輸入／操作","預期與實際"],[(x,y,z+"；均 Pass") for x,y,z in integration],[80,230,195])
t.p("共 36 項 unittest 通過：10 項作業 2 回歸、6 項相依測試、12 項 service、8 項 HTTP。test-results.csv 保存逐項 expected 與 actual；tests.txt 保存標準日誌，錯誤輸入被正確攔截才算通過。")
t.p("實際瀏覽器已確認新增任務、時段、草稿與確認歷史；HTTP walkthrough 另外確認匯入、排程、確認與 CSV。瀏覽器檢查是開發者操作，沒有正式招募使用者或計算滿意度。")
t.p("期末 CI 尚待上傳執行；預備流程會額外驗證容器重啟後資料與歷史仍存在。已通過的本機 SQLite 重開測試，不等於已完成 Podman volume 重啟測試。")
t.page()
t.h("13 容器與部署")
t.p("Containerfile 使用 python:3.12-slim、非 root UID 10001，複製 Agent、API、web、baseline、data 與 tests。/state 歸應用帳號；named volume 用於資料保存。沒有套件下載步驟或模型服務。")
t.p("建置：podman build -t coursepilot:final .；建立 volume：podman volume create coursepilot-state；啟動：podman run -d --name coursepilot-final -p 127.0.0.1:8765:8765 -v coursepilot-state:/state coursepilot:final。")
t.h("14 安裝與操作")
t.p("Windows／macOS 使用者先備妥 Podman machine。按 README 的 Install → Configure → Build → Run → Test 執行，打開本機網址。CLI 可用 python coursepilot.py plan --case dependency；本機測試使用 python tools/run_tests.py。")
t.p("展示順序：匯入範例 → 檢視相依 → 產生草稿 → 確認 → 匯出 → 更新進度 → 重排 → 失敗情境。資料備份分工作區 JSON 與完整 SQLite；停止容器後再備份資料庫。")
t.h("15 系統限制與後續")
t.p("本版不支援 PDF 擷取、RAG、LLM、自動作業提交、多人帳號或部分完成百分比；任務工時和來源需人工確認。排程啟發式不保證找到所有存在的解。")
t.p("持續改進方向：追加未見案例與真實課程資料、較完整限制求解器、草稿清理及部分進度；有明確需求後才加入文件擷取與自然語言介面。")
t.h("提交與來源")
t.p("期末工作流程名稱 CoursePilot Final verification，成功 artifact 為 coursepilot-final-evidence。提交 repository 連結、三份 PDF 及最新 CI 證據；操作步驟見 docs/SUBMISSION.md。")
t.p("依據：課程規範第 8.1–8.6 節、第 11 節；原 CoursePilot 規劃書、baseline 原碼與本次 evidence。技術文件的未適用章節已明列理由，沒有將自我評估視為教師成績。")
t.finish()

s=Report("Self_Assessment.pdf","CoursePilot 期末自我評估")
s.title("CoursePilot 期末自我評估")
s.p("本報告依交付物與可觀察測試評估原型完成程度，不預填教師分數，也不將待完成的 GitHub 提交視為已完成。")
s.h("一 成果與完成狀態")
s.table(["面向","目前證據","狀態"],[
 ("專案延續","原問題、FR 編號、HW2/HW3 baseline 與比較","完成"),
 ("正式規劃","6 頁文件，明列範圍調整、需求與限制","完成"),
 ("技術報告","10 頁文件，涵蓋架構、工具、Memory、部署及評估","完成"),
 ("可執行系統","CLI 加 Web，SQLite、確認歷史與匯出","本機完成"),
 ("功能測試","36 項 unittest 與 HTTP walkthrough","本機通過"),
 ("比較實驗","固定 16 例，各版 5 次，160 次追蹤","本機完成"),
 ("期末 Podman","Containerfile、volume、Final workflow","待新版 CI"),
 ("GitHub／展示／繳交","操作指南與展示腳本","待實際完成")],[95,325,85])
s.h("二 可主張的成果")
s.p("相依診斷案例通過數由 9/16 提升為 16/16，原功能對照維持 8/8；非法依賴及循環會被拒絕。期末服務測試驗證草稿不自動成為歷史、過期草稿拒絕、重複確認冪等與重開資料保存。")
s.p("實際瀏覽器已測試任務、時段、產生草稿與確認；沒有正式使用者研究，不能主張已提升學習效率或成績。工作區來源為人工輸入，也不能稱為文件查證能力。")
s.page()
s.h("三 不足與風險檢討")
s.table(["不足","影響與可行改進"],[
 ("初期功能範圍較大","未交付 PDF/RAG；正式計畫已調整，不以未實作功能充數。"),
 ("診斷資料有限","固定人工案例，未有盲測；補充不同課程與新相依圖。"),
 ("工時與進度粒度","整項 done/pending、半小時；可加入剩餘工時與細粒度進度。"),
 ("規劃不是最佳化證明","可能找不到可行解；以限制求解器作後續比較。"),
 ("單機服務與資料保存","不宜公開部署；備份與草稿保留政策仍可加強。"),
 ("容器證據與提交","目前不能聲稱期末 CI 通過；必須更新 GitHub 並取得最新綠勾。")],[150,355])
s.h("四 課程評量對照")
s.p("規劃文件對應課程 15%，技術報告對應 8%，可執行系統對應 12%，測試評估對應 5%。以上是教師評量權重，不是本專案自評得分。每項證據可由 README 與 TRACEABILITY 查核。")
s.h("五 提交前檢查")
s.p("確認根目錄檔案完整，同名檔案確實更新，Final workflow 成功且 artifact 可下載；再確認 repository 可供老師助教讀取。閱讀三份 PDF，實際操作五分鐘展示，最後依課程管道提交。")
s.p("本機 Python 的成功結果與期末容器結果分開保存。對外說明僅使用實際可驗證功能與測試結論，未完成功能及待測項目保留在正式文件中。")
s.finish()
print("Created final plan, technical report and self-assessment PDFs")
