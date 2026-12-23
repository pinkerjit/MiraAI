(() => {
const $=id=>document.getElementById(id);
function csrfToken(){const item=document.cookie.split("; ").find(x=>x.startsWith("mira_admin_csrf="));return item?decodeURIComponent(item.split("=").slice(1).join("=")):""}
function headers(json=true,method="GET"){const h={...(json?{"Content-Type":"application/json"}:{})};if(["POST","PUT","PATCH","DELETE"].includes(method.toUpperCase())&&csrfToken())h["X-CSRF-Token"]=csrfToken();return h}
async function api(path,opts={}){const method=(opts.method||"GET").toUpperCase();const r=await fetch(path,{...opts,credentials:"same-origin",headers:{...headers(opts.body!==undefined,method),...(opts.headers||{})}});if(r.status===401)throw Error("Admin sign-in required or session expired.");const data=await r.json().catch(()=>({}));if(!r.ok)throw Error(data.detail||"Request failed");return data}
function showLogin(){$("loginView").hidden=false;$("dashboard").hidden=true}
async function showDashboard(){ $("loginView").hidden=true;$("dashboard").hidden=false;$("adminStatus").textContent="Signed in · Admin";await refresh()}
async function login(){try{await api("/api/admin/login",{method:"POST",body:JSON.stringify({username:$("adminUser").value,password:$("adminPass").value})});$("adminPass").value="";await showDashboard()}catch(e){$("loginError").textContent=e.message}}
$("loginForm").addEventListener("submit",e=>{e.preventDefault();login()});
$("logout").onclick=async()=>{try{await api("/api/admin/logout",{method:"POST"})}catch(e){}$("adminPass").value="";showLogin()};
async function refresh(){const s=await api("/api/admin/stats");$("statWords").textContent=s.dictionary_entries;$("statCorpus").textContent=s.corpus_records;$("statApproved").textContent=s.approved_consented;$("statPending").textContent=s.pending_review;$("datasetWords").textContent=s.language_dataset?.word||0;$("datasetPhrases").textContent=s.language_dataset?.phrase||0;$("datasetSentences").textContent=s.language_dataset?.sentence||0;$("datasetReviewed").textContent=s.language_dataset?.reviewed||0;await loadWords();await loadRecords()}
document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("active",x===b));["dictionary","language","corpus","voice","export","security"].forEach(k=>$(k+"Panel").hidden=k!==b.dataset.tab);if(b.dataset.tab==="security")loadAudit();if(b.dataset.tab==="language")loadDataset();if(b.dataset.tab==="voice")window.dispatchEvent(new Event("mira:voice-tab-open"))});
function show(el,on){$(el).hidden=!on}
$("newWord").onclick=()=>{ $("dictionaryForm").reset();$("wordId").value="";$("wordFormTitle").textContent="New dictionary entry";show("wordForm",true)};
$("cancelWord").onclick=()=>show("wordForm",false);
$("dictionaryForm").onsubmit=async e=>{e.preventDefault();const id=$("wordId").value;const body={term:$("wordTerm").value,meaning:$("wordMeaning").value,example:$("wordExample").value,dialect:$("wordDialect").value,notes:$("wordNotes").value};try{await api(id?"/api/admin/dictionary/"+id:"/api/admin/dictionary",{method:id?"PUT":"POST",body:JSON.stringify(body)});show("wordForm",false);await refresh()}catch(e){alert(e.message)}};
async function loadWords(){const rows=await api("/api/admin/dictionary?q="+encodeURIComponent($("wordSearch").value));$("wordList").innerHTML="";rows.forEach(x=>{const el=document.createElement("article");el.className="entry";const d=document.createElement("div");const h=document.createElement("h3");h.textContent=x.term+" — "+x.meaning;const p=document.createElement("p");p.textContent=x.example||"No example";const sm=document.createElement("small");sm.textContent=x.dialect+" · "+(x.notes||"");d.append(h,p,sm);const a=document.createElement("div");a.className="entry-actions";const edit=document.createElement("button");edit.textContent="Edit";edit.onclick=()=>{ $("wordId").value=x.id;$("wordTerm").value=x.term;$("wordMeaning").value=x.meaning;$("wordExample").value=x.example;$("wordDialect").value=x.dialect;$("wordNotes").value=x.notes;$("wordFormTitle").textContent="Edit dictionary entry";show("wordForm",true);};const del=document.createElement("button");del.textContent="Delete";del.onclick=async()=>{if(confirm("Delete this dictionary entry?")){await api("/api/admin/dictionary/"+x.id,{method:"DELETE"});refresh()}};a.append(edit,del);el.append(d,a);$("wordList").append(el)});if(!rows.length)$("wordList").textContent="No dictionary entries yet."}
$("wordSearch").oninput=()=>loadWords();
$("newRecord").onclick=()=>{$("corpusForm").reset();$("recordId").value="";$("recordFormTitle").textContent="Add contributed transcript";show("recordForm",true)};
$("cancelRecord").onclick=()=>show("recordForm",false);
$("corpusForm").onsubmit=async e=>{e.preventDefault();const id=$("recordId").value;const body={transcript:$("transcript").value,translation:$("translation").value,source:$("recordSource").value,status:$("recordStatus").value,consent:$("recordConsent").checked,notes:$("recordNotes").value};try{await api(id?"/api/admin/corpus/"+id:"/api/admin/corpus",{method:id?"PUT":"POST",body:JSON.stringify(body)});show("recordForm",false);await refresh()}catch(e){alert(e.message)}};
$("recordFilter").onchange=()=>loadRecords();
async function loadRecords(){const rows=await api("/api/admin/corpus"+($("recordFilter").value?"?status="+$("recordFilter").value:""));$("recordList").innerHTML="";rows.forEach(x=>{const el=document.createElement("article");el.className="entry";const d=document.createElement("div");const h=document.createElement("h3");h.textContent="Record #"+x.id+" · "+x.status+(x.consent?" · consented":" · NO CONSENT");const p=document.createElement("p");p.textContent=x.transcript;const sm=document.createElement("small");sm.textContent=(x.translation||"No translation")+" · Source: "+x.source;d.append(h,p,sm);const a=document.createElement("div");a.className="entry-actions";const edit=document.createElement("button");edit.textContent="Review / edit";edit.onclick=()=>{$("recordId").value=x.id;$("transcript").value=x.transcript;$("translation").value=x.translation;$("recordSource").value=x.source;$("recordStatus").value=x.status;$("recordConsent").checked=!!x.consent;$("recordNotes").value=x.notes;show("recordForm",true)};const del=document.createElement("button");del.textContent="Delete";del.onclick=async()=>{if(confirm("Permanently delete this transcript?")){await api("/api/admin/corpus/"+x.id,{method:"DELETE"});refresh()}};a.append(edit,del);el.append(d,a);$("recordList").append(el)});if(!rows.length)$("recordList").textContent="No transcript records."}
let datasetOffset=0;
function datasetParams(){
 const p=new URLSearchParams();
 if($("datasetType").value)p.set("entry_type",$("datasetType").value);
 if($("datasetScript").value)p.set("script",$("datasetScript").value);
 if($("datasetReview").value)p.set("review_status",$("datasetReview").value);
 if($("datasetSearch").value)p.set("q",$("datasetSearch").value);
 p.set("offset",String(datasetOffset));p.set("limit","100");return p;
}
function openDatasetReview(x){
 $("reviewEntryId").value=x.id;$("reviewMeitei").value=x.meitei_text;$("reviewEnglish").value=x.english_text;
 $("reviewTransliteration").value=x.transliteration||"";$("reviewScript").value=x.script;
 $("reviewCategory").value=x.category;$("reviewStatus").value=x.review_status;$("reviewNotes").value=x.notes||"";
 $("reviewSource").textContent="Source: "+x.source;$("reviewLicense").textContent="License: "+x.license;
 $("datasetReviewEditor").hidden=false;$("datasetReviewEditor").scrollIntoView({behavior:"smooth",block:"start"});
}
$("cancelDatasetReview").onclick=()=>{$("datasetReviewEditor").hidden=true};
$("datasetReviewForm").onsubmit=async e=>{
 e.preventDefault();const id=$("reviewEntryId").value;
 const original=datasetRows.find(x=>String(x.id)===String(id));if(!original)return;
 const status=$("reviewStatus").value;
 if(status==="reviewed"&&!confirm("Confirm that a fluent Meitei reviewer checked this text, meaning and script against the cited source?"))return;
 const body={entry_type:original.entry_type,meitei_text:$("reviewMeitei").value,english_text:$("reviewEnglish").value,
 transliteration:$("reviewTransliteration").value,script:$("reviewScript").value,category:$("reviewCategory").value,
 source:original.source,license:original.license,review_status:status,notes:$("reviewNotes").value};
 try{await api("/api/admin/language-dataset/"+id,{method:"PUT",body:JSON.stringify(body)});
 $("datasetReviewEditor").hidden=true;await refresh();await loadDataset();}
 catch(err){alert(err.message)}
};
let datasetRows=[];
async function loadDataset(){
 try{
 const rows=await api("/api/admin/language-dataset?"+datasetParams());datasetRows=rows;
 $("datasetList").innerHTML="";
 rows.forEach(x=>{
  const el=document.createElement("article");el.className="entry";const d=document.createElement("div");
  const h=document.createElement("h3");h.textContent="["+x.entry_type+"] "+x.meitei_text+" — "+x.english_text;
  const p=document.createElement("p");p.textContent=x.transliteration||"No transliteration";
  const sm=document.createElement("small");sm.textContent=x.script+" · "+x.category+" · "+x.review_status+" · "+x.source+" · "+x.license;
  d.append(h,p,sm);const actions=document.createElement("div");actions.className="entry-actions";
  const edit=document.createElement("button");edit.textContent="Edit / review";edit.onclick=()=>openDatasetReview(x);
  actions.append(edit);el.append(d,actions);$("datasetList").append(el);
 });
 if(!rows.length)$("datasetList").textContent="No matching language entries.";
 $("datasetPage").textContent="Page "+(Math.floor(datasetOffset/100)+1);
 $("datasetPrevious").disabled=datasetOffset===0;$("datasetNext").disabled=rows.length<100;
 }catch(e){$("datasetList").textContent=e.message}
}
function resetDatasetPage(){datasetOffset=0;loadDataset()}
$("datasetType").onchange=resetDatasetPage;$("datasetScript").onchange=resetDatasetPage;
$("datasetReview").onchange=resetDatasetPage;$("datasetSearch").oninput=resetDatasetPage;
$("datasetPrevious").onclick=()=>{datasetOffset=Math.max(0,datasetOffset-100);loadDataset()};
$("datasetNext").onclick=()=>{datasetOffset+=100;loadDataset()};
async function loadAudit(){try{const rows=await api("/api/admin/audit");$("auditList").innerHTML="";rows.forEach(x=>{const el=document.createElement("article");el.className="entry";const d=document.createElement("div");const h=document.createElement("h3");h.textContent=x.action+" · "+x.target;const p=document.createElement("p");p.textContent=x.actor+" · "+x.source_ip+" · "+x.created_at;d.append(h,p);el.append(d);$("auditList").append(el)});if(!rows.length)$("auditList").textContent="No admin activity recorded yet."}catch(e){$("auditList").textContent=e.message}}
$("downloadBackup").onclick=async()=>{try{const r=await fetch("/api/admin/backup",{credentials:"same-origin",headers:headers(false,"GET")});if(!r.ok)throw Error("Backup failed. Please sign in again.");const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="mira-database-backup.sqlite3";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$("backupMessage").textContent="Database backup downloaded. Store it securely."}catch(e){$("backupMessage").textContent=e.message}};
$("exportData").onclick=async()=>{try{const rows=await api("/api/admin/export");const blob=new Blob([JSON.stringify(rows,null,2)],{type:"application/json"});const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="mira-manipuri-consented-training.json";a.click();URL.revokeObjectURL(url);$("exportMessage").textContent=rows.length+" approved, consented records exported."}catch(e){$("exportMessage").textContent=e.message}};
api("/api/admin/session").then(()=>showDashboard()).catch(showLogin);
})();
