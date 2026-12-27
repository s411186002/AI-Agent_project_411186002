"use strict";
let current, token, draft;
const $ = id => document.getElementById(id);
const txt = (tag, value, cls) => {const e=document.createElement(tag);e.textContent=value;if(cls)e.className=cls;return e;};
function message(value,error=false){$("message").textContent=value;$("message").className=error?"error":"";}
async function api(path,body){
 const options=body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-CoursePilot":token},body:JSON.stringify(body)};
 const r=await fetch(path,options);const value=await r.json();if(!r.ok)throw Error(value.error||"操作未完成");return value;
}
async function guard(fn){try{await fn();}catch(e){message(e.message,true);}}
function button(label,fn){const e=txt("button",label,"secondary");e.type="button";e.onclick=()=>guard(fn);return e;}
function cell(row,value){const e=document.createElement("td");if(typeof value==="string")e.textContent=value;else e.append(value);row.append(e);return e;}
function formatted(value){return value?value.replace("T"," ").replace("+08:00",""):"期限待確認";}
async function load(){
 const s=await api("/api/state");current=s;token=s.token;draft=null;render();
 $("plan").replaceChildren(txt("p","尚未產生草稿。","muted"));$("trace").textContent="尚無紀錄";
 await history();message("已載入工作區。每次儲存均會保留在本機資料庫。");
}
async function save(data){
 current=await api("/api/state",{revision:current.revision,data});draft=null;render();
 $("plan").replaceChildren(txt("p","資料已更新，請重新產生草稿。","muted"));await history();message("已儲存；請重新產生草稿。");
}
function render(){
 $("tasks").replaceChildren();
 for(const t of current.data.tasks){
  const row=document.createElement("tr"),label=txt("div",t.title);label.append(txt("div",t.id,"muted"));cell(row,label);
  cell(row,formatted(t.due)+"／"+t.minutes+" 分鐘");cell(row,t.source+"；前置："+((t.dependencies||[]).join(", ")||"無"));
  const actions=txt("div",t.status==="done"?"已完成":"待處理");const group=txt("div","","actions");
  group.append(button("編輯",async()=>{ $("editing").value=t.id;$("title").value=t.title;$("due").value=(t.due||"").slice(0,16);$("minutes").value=t.minutes;$("source").value=t.source;$("deps").value=(t.dependencies||[]).join(", ");$("title").focus();}),
   button(t.status==="done"?"改為待處理":"標為完成",async()=>{const data=structuredClone(current.data);data.tasks.find(x=>x.id===t.id).status=t.status==="done"?"pending":"done";await save(data);}),
   button("刪除",async()=>{const data=structuredClone(current.data);data.tasks=data.tasks.filter(x=>x.id!==t.id);await save(data);}));
  actions.append(group);cell(row,actions);$("tasks").append(row);
 }
 if(!current.data.tasks.length){const r=document.createElement("tr"),c=txt("td","尚無任務，請新增或匯入範例。");c.colSpan=4;r.append(c);$("tasks").append(r);}
 $("windows").replaceChildren();current.data.windows.forEach((w,i)=>{const li=txt("li",formatted(w.start)+" 至 "+formatted(w.end)+" ");li.append(button("刪除",async()=>{const data=structuredClone(current.data);data.windows.splice(i,1);await save(data);}));$("windows").append(li);});
}
function resetForm(){$("task-form").reset();$("editing").value="";}
$("task-form").onsubmit=e=>{e.preventDefault();guard(async()=>{
 const data=structuredClone(current.data),existing=data.tasks.find(t=>t.id===$("editing").value);
 const t={id:existing?.id||("T"+Date.now().toString(36)),title:$("title").value.trim(),due:$("due").value?$("due").value+":00+08:00":null,minutes:Number($("minutes").value),source:$("source").value.trim(),dependencies:$("deps").value.split(",").map(s=>s.trim()).filter(Boolean),status:existing?.status||"pending"};
 if(existing)data.tasks[data.tasks.indexOf(existing)]=t;else data.tasks.push(t);await save(data);resetForm();
});};
$("cancel-edit").onclick=resetForm;
$("window-form").onsubmit=e=>{e.preventDefault();guard(async()=>{const data=structuredClone(current.data);data.windows.push({start:$("start").value+":00+08:00",end:$("end").value+":00+08:00"});await save(data);$("window-form").reset();});};
function showPlan(result,id,confirmed){
 const node=$("plan");node.replaceChildren(txt("h3",result.message));
 if(result.remaining_minutes&&Object.keys(result.remaining_minutes).length)node.append(txt("p","未排入工時："+Object.entries(result.remaining_minutes).map(([k,v])=>k+"："+v+" 分鐘").join("；")));
 const table=document.createElement("table"),head=document.createElement("tr");["任務","開始","結束"].forEach(x=>head.append(txt("th",x)));table.append(head);
 (result.schedule||[]).forEach(b=>{const r=document.createElement("tr"),t=(result.tasks||[]).find(t=>t.id===b.id);cell(r,t?t.title+"（"+b.id+"）":b.id);cell(r,formatted(b.start));cell(r,formatted(b.end));table.append(r);});if(result.schedule?.length){const wrap=txt("div","","scroll");wrap.append(table);node.append(wrap);}
 if(id&&!confirmed)node.append(button("確認並保存這份計畫",async()=>{await api("/api/confirm",{id});message("計畫已確認，歷史版本已保存。");showPlan(result,id,true);await history();}));
 if(id&&confirmed){const a=txt("a","下載計畫 CSV","download");a.href="/api/export?id="+encodeURIComponent(id);node.append(a);}
 $("trace").textContent=JSON.stringify(result.trace,null,2);
}
$("preview").onclick=()=>guard(async()=>{draft=await api("/api/preview",{});showPlan(draft.result,draft.id,false);message(draft.result.message);});
async function history(){
 const list=await api("/api/history");$("history").replaceChildren();
 for(const p of list){const li=txt("li","確認版本 "+p.id.slice(0,8)+"　"+new Date(p.created_at).toLocaleString("zh-TW",{timeZone:"Asia/Taipei"})+"　");li.append(button("檢視與匯出",async()=>{const item=await api("/api/plan?id="+encodeURIComponent(p.id));showPlan(item.result,item.id,true);message("目前顯示歷史快照，不會覆蓋工作區。");}));$("history").append(li);}
 if(!list.length)$("history").append(txt("li","尚無已確認計畫。","muted"));
}
function download(name,text){const url=URL.createObjectURL(new Blob([text],{type:"application/json"})),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$("backup").onclick=()=>download("coursepilot-workspace.json",JSON.stringify(current.data,null,2));
$("import").onclick=()=>guard(async()=>{const file=$("file").files[0];if(!file)throw Error("請先選擇 JSON 檔");if(file.size>1024*1024)throw Error("檔案上限為 1 MB");const data=JSON.parse(await file.text());await save(data);$("file").value="";});
$("reload").onclick=()=>guard(load);
guard(load);
