(()=> {
"use strict";
const $=id=>document.getElementById(id);
const status=(message,type="")=>{const el=$("status");el.textContent=message;el.className="status"+(type?" "+type:"");};
const csrf=()=>document.cookie.split(";").map(v=>v.trim()).find(v=>v.startsWith("mira_csrf="))?.slice("mira_csrf=".length)||"";
async function api(path,opts={}) {
 const method=(opts.method||"GET").toUpperCase();
 const headers={...(opts.body?{"Content-Type":"application/json"}:{}),...(opts.headers||{})};
 if(!["GET","HEAD","OPTIONS"].includes(method)) headers["X-CSRF-Token"]=csrf();
 const response=await fetch("/api/auth"+path,{...opts,method,headers,credentials:"same-origin"});
 const data=await response.json().catch(()=>({}));
 if(!response.ok) {
  const detail=Array.isArray(data.detail)?data.detail.map(x=>x.msg||"Invalid input").join(" "):(data.detail||data.message);
  throw new Error(detail||("Request failed ("+response.status+")."));
 }
 return data;
}
function view(name){["register","login","forgot","profile"].forEach(id=>$(id).classList.toggle("hidden",id!==name));}
function setBusy(id,busy){const el=$(id);el.disabled=busy;el.dataset.label??=el.textContent;el.textContent=busy?"Please wait…":el.dataset.label;}
async function refresh() {
 try {
  const data=await api("/me");
  view("profile");
  $("who").textContent=data.user.display_name+" · "+data.user.email;
  $("newName").value=data.user.display_name||"";
  await loadSessions();
  status("You are signed in.","success");
 } catch(error) {
  if(/sign in|session expired/i.test(error.message)) {view("register");status("Sign in or create an account to continue.");}
  else {status("Could not load your account: "+error.message,"error");}
 }
}
async function loadSessions(){
 const rows=await api("/sessions");
 const host=$("sessions");host.replaceChildren();
 if(!rows.length){const p=document.createElement("p");p.className="muted";p.textContent="No active sessions found.";host.append(p);return;}
 rows.forEach(session=>{
  const item=document.createElement("div");item.className="session";
  const info=document.createElement("div");
  const name=document.createElement("strong");name.textContent=session.device||"Unknown device";
  const detail=document.createElement("small");detail.textContent="Last active: "+(session.last_seen||"Unknown")+" · Expires: "+(session.expires_at||"Unknown");
  info.append(name,document.createElement("br"),detail);
  const revoke=document.createElement("button");revoke.type="button";revoke.textContent="Revoke";
  revoke.addEventListener("click",async()=>{if(!confirm("Sign out this device?"))return;revoke.disabled=true;try{await api("/sessions/"+encodeURIComponent(session.id),{method:"DELETE"});await loadSessions();status("Device session revoked.","success");}catch(e){revoke.disabled=false;status(e.message,"error");}});
  item.append(info,revoke);host.append(item);
 });
}
$("showLogin").addEventListener("click",e=>{e.preventDefault();view("login");status("");});
$("showRegister").addEventListener("click",e=>{e.preventDefault();view("register");status("");});
$("showForgot").addEventListener("click",e=>{e.preventDefault();$("forgotEmail").value=$("loginEmail").value;view("forgot");status("");});
$("backLogin").addEventListener("click",()=>{view("login");status("");});
$("signup").addEventListener("click",async()=>{setBusy("signup",true);try{await api("/register",{method:"POST",body:JSON.stringify({email:$("email").value.trim(),password:$("password").value,display_name:$("name").value.trim()})});await refresh();}catch(e){status(e.message,"error");}finally{setBusy("signup",false);}});
$("signin").addEventListener("click",async()=>{setBusy("signin",true);try{await api("/login",{method:"POST",body:JSON.stringify({email:$("loginEmail").value.trim(),password:$("loginPassword").value})});await refresh();}catch(e){status(e.message,"error");}finally{setBusy("signin",false);}});
$("sendReset").addEventListener("click",async()=>{setBusy("sendReset",true);try{const data=await api("/password/forgot",{method:"POST",body:JSON.stringify({email:$("forgotEmail").value.trim()})});status(data.message||"If an account exists, reset instructions will be sent.","success");}catch(e){status(e.message,"error");}finally{setBusy("sendReset",false);}});
$("saveName").addEventListener("click",async()=>{setBusy("saveName",true);try{await api("/profile",{method:"PATCH",body:JSON.stringify({display_name:$("newName").value.trim()})});$("who").textContent=$("newName").value.trim()+" · "+$("who").textContent.split(" · ").slice(1).join(" · ");status("Profile updated.","success");}catch(e){status(e.message,"error");}finally{setBusy("saveName",false);}});
$("changePassword").addEventListener("click",async()=>{setBusy("changePassword",true);try{await api("/password/change",{method:"POST",body:JSON.stringify({current_password:$("currentPassword").value,new_password:$("newPassword").value})});$("currentPassword").value="";$("newPassword").value="";await loadSessions();status("Password changed. Other device sessions were revoked.","success");}catch(e){status(e.message,"error");}finally{setBusy("changePassword",false);}});
$("logout").addEventListener("click",async()=>{setBusy("logout",true);try{await api("/logout",{method:"POST"});view("login");status("You have been signed out.","success");}catch(e){status(e.message,"error");}finally{setBusy("logout",false);}});
$("export").addEventListener("click",async()=>{setBusy("export",true);try{const data=await api("/export");const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="mira-account-export.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);status("Account export downloaded.","success");}catch(e){status(e.message,"error");}finally{setBusy("export",false);}});
$("delete").addEventListener("click",async()=>{if(!confirm("Permanently delete your account and server conversations? This cannot be undone."))return;setBusy("delete",true);try{await api("/account",{method:"DELETE",body:JSON.stringify({password:$("deletePassword").value})});view("register");$("deletePassword").value="";status("Account deleted.","success");}catch(e){status(e.message,"error");}finally{setBusy("delete",false);}});
refresh();
})();