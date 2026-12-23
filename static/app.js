const $ = (id) => document.getElementById(id);
const messagesEl = $("messages");
const promptEl = $("prompt");
const STORAGE_KEY = "mira-ai-chat-v2";
let history = [];
function loadHistory() {
  try { const saved=JSON.parse(localStorage.getItem(STORAGE_KEY)||"[]"); if(Array.isArray(saved)) history=saved.filter(m=>["user","assistant"].includes(m.role)&&typeof m.content==="string").slice(-60); } catch { history=[]; }
  if(history.length){$("welcome").hidden=true;history.forEach(m=>renderMessage(m.role,m.content));}
}
function saveHistory(){try{localStorage.setItem(STORAGE_KEY,JSON.stringify(history.slice(-60)));}catch{}}
function renderMessage(role,content){
  const row=document.createElement("div");row.className="message "+role;
  const avatar=document.createElement("div");avatar.className="avatar";avatar.textContent=role==="user"?"Y":"✦";
  const body=document.createElement("div");body.className="message-body";const text=document.createElement("div");text.textContent=content;body.append(text);
  row.append(avatar,body);
  if(role==="assistant" && content!=="Mira is thinking…"){
    const actions=document.createElement("div");actions.className="message-actions";
    const speak=document.createElement("button");speak.type="button";speak.className="mini-button mira-speak";speak.textContent="🔊 Listen";speak.dataset.text=content.slice(0,4000);actions.append(speak);body.append(actions);
  }
  messagesEl.append(row);$("conversation").scrollTop=$("conversation").scrollHeight;return row;
}
function addMessage(role,content){if(role==="user")$("welcome").hidden=true;return renderMessage(role,content);}
function setBusy(busy){$("sendBtn").disabled=busy;$("sendBtn").textContent=busy?"…":"↑";}
async function sendMessage(raw){
  const text=raw.trim();if(!text||$("sendBtn").disabled)return;
  addMessage("user",text);history.push({role:"user",content:text});saveHistory();promptEl.value="";promptEl.style.height="auto";setBusy(true);
  const waiting=addMessage("assistant","Mira is thinking…");waiting.querySelector(".message-body").classList.add("typing");
  try{
    const response=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages:history.slice(-30),language:$("language").value})});
    const data=await response.json().catch(()=>({}));if(!response.ok)throw new Error(data.detail||"Mira could not get a response.");
    waiting.remove();history.push({role:"assistant",content:data.reply});saveHistory();addMessage("assistant",data.reply);
  }catch(error){waiting.remove();addMessage("assistant","I couldn't connect: "+error.message);}
  finally{setBusy(false);promptEl.focus();}
}
$("sendBtn").addEventListener("click",()=>sendMessage(promptEl.value));
promptEl.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();sendMessage(promptEl.value);}});
promptEl.addEventListener("input",()=>{promptEl.style.height="auto";promptEl.style.height=Math.min(promptEl.scrollHeight,160)+"px";});
function newChat(){history=[];saveHistory();messagesEl.innerHTML="";$("welcome").hidden=false;promptEl.value="";promptEl.focus();}
$("newChat").addEventListener("click",newChat);$("mobileNew").addEventListener("click",newChat);
document.querySelectorAll(".suggestion").forEach(b=>b.addEventListener("click",()=>sendMessage(b.dataset.prompt)));
async function checkStatus(){try{const r=await fetch("/api/health");const s=await r.json();const ready=s.configured===true;$("statusDot").classList.toggle("ok",ready);$("statusText").textContent=s.offline_ready?"Local · "+s.model:(ready?"Model missing · pull "+s.model:"Local model server offline");}catch{$("statusText").textContent="Backend unavailable";}}
loadHistory();checkStatus();
if("serviceWorker"in navigator&&location.protocol.startsWith("http"))window.addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{}));
