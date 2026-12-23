/* Mira AI user experience enhancements: settings, attachments, theme and chat export. No user-facing STT/TTS. */
(() => {
 const $=id=>document.getElementById(id), KEY="mira-advanced-settings-v2";
 const defaults={theme:"dark",webSearch:false,memory:"",personality:"warm"};let settings={...defaults},pending=[];
 try{settings={...defaults,...JSON.parse(localStorage.getItem(KEY)||"{}")}}catch{}
 const nativeFetch=window.fetch.bind(window);
 const persist=()=>localStorage.setItem(KEY,JSON.stringify(settings));
 const toast=message=>{let el=$("miraToast");if(!el){el=document.createElement("div");el.id="miraToast";el.className="mira-toast";document.body.append(el)}el.textContent=message;el.classList.add("visible");clearTimeout(el.timer);el.timer=setTimeout(()=>el.classList.remove("visible"),2600)};
 const makeButton=(label,title,fn)=>{const b=document.createElement("button");b.type="button";b.className="advanced-button";b.textContent=label;b.title=title;b.onclick=fn;return b};
 function theme(){document.documentElement.dataset.theme=settings.theme;document.querySelector('meta[name="theme-color"]')?.setAttribute("content",settings.theme==="light"?"#f5f3fa":"#101018")}
 function exportChat(){
  let conversations=[];
  try{const saved=JSON.parse(localStorage.getItem("mira-conversations-v1")||"[]");if(Array.isArray(saved))conversations=saved}catch{}
  if(!conversations.length){try{const legacy=JSON.parse(localStorage.getItem("mira-ai-chat-v2")||"[]");if(Array.isArray(legacy)&&legacy.length)conversations=[{id:"legacy-export",title:"Imported conversation",updatedAt:Date.now(),messages:legacy}]}catch{}}
  const backup={app:"Mira AI",format:"mira-conversations",version:1,exportedAt:new Date().toISOString(),conversations};
  const url=URL.createObjectURL(new Blob([JSON.stringify(backup,null,2)],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="mira-conversations-backup.json";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);toast("Conversation backup exported.");
 }
 function importChats(){
  const input=document.createElement("input");input.type="file";input.accept=".json,application/json";
  input.onchange=async()=>{
   const file=input.files?.[0];if(!file)return;
   if(file.size>10*1024*1024){toast("Backup file must be 10 MB or smaller.");return}
   try{
    const backup=JSON.parse(await file.text());
    if(backup?.app!=="Mira AI"||backup?.format!=="mira-conversations"||backup?.version!==1||!Array.isArray(backup.conversations))throw new Error("This is not a supported Mira conversation backup.");
    if(backup.conversations.length>1000)throw new Error("Backup contains too many conversations.");
    const incoming=backup.conversations.map((item,index)=>{
     if(!item||!Array.isArray(item.messages))throw new Error("Conversation "+(index+1)+" has an invalid message list.");
     const messages=item.messages.filter(m=>m&&["user","assistant"].includes(m.role)&&typeof m.content==="string").slice(-100);
     if(messages.length!==item.messages.length)throw new Error("A conversation contains unsupported messages. Import was cancelled.");
     return{id:String(item.id||"import-"+index).slice(0,120),title:String(item.title||"Imported conversation").slice(0,60),updatedAt:Number(item.updatedAt)||Date.now(),messages};
    });
    const existing=(()=>{try{const v=JSON.parse(localStorage.getItem("mira-conversations-v1")||"[]");return Array.isArray(v)?v:[]}catch{return[]}})();
    const merged=new Map(existing.map(item=>[item.id,item]));
    incoming.forEach(item=>{const previous=merged.get(item.id);if(!previous||item.updatedAt>=previous.updatedAt)merged.set(item.id,item)});
    const result=[...merged.values()].sort((a,b)=>b.updatedAt-a.updatedAt).slice(0,100);
    localStorage.setItem("mira-conversations-v1",JSON.stringify(result));
    localStorage.removeItem("mira-ai-chat-v2");
    toast("Imported "+incoming.length+" conversation(s). Reloading…");
    setTimeout(()=>location.reload(),700);
   }catch(error){toast(error.message||"Could not import this backup.");}
  };
  input.click();
 }
 function settingsDialog(){
  const d=document.createElement("dialog");d.className="mira-dialog";d.innerHTML=`<form method="dialog" class="settings-card"><div class="settings-heading"><div><small>MIRA AI</small><h2>Personalize Mira</h2></div><button class="dialog-close" aria-label="Close">×</button></div><label class="setting-row"><span>Appearance</span><select id="miraTheme"><option value="dark">Dark</option><option value="light">Light</option></select></label><label class="setting-row"><span>Assistant personality</span><select id="miraPersonality"><option value="warm">Warm & friendly</option><option value="professional">Professional</option><option value="concise">Short & direct</option><option value="creative">Creative</option></select></label><label class="memory-label" for="miraMemory">Memory notes <small>Stored on this device and sent with chat requests. Do not store secrets or sensitive information.</small></label><textarea id="miraMemory" rows="4" maxlength="3000" placeholder="Example: I prefer concise answers."></textarea><div class="settings-actions"><button value="cancel" class="secondary-action">Close</button><button id="miraSave" class="primary-action">Save settings</button></div></form>`;
  document.body.append(d);$("miraTheme").value=settings.theme;$("miraPersonality").value=settings.personality;$("miraMemory").value=settings.memory;
  $("miraSave").onclick=e=>{e.preventDefault();settings.theme=$("miraTheme").value;settings.personality=$("miraPersonality").value;settings.memory=$("miraMemory").value.trim();persist();theme();d.close();toast("Settings saved on this device.")};return d;
 }
 function attachments(){
  const input=document.createElement("input");input.type="file";input.accept="image/jpeg,image/png,image/webp,application/pdf,text/plain";input.multiple=true;input.hidden=true;document.body.append(input);
  const left=document.querySelector(".composer-left");left.append(makeButton("＋","Attach image, PDF or TXT",()=>input.click()));
  const preview=document.createElement("div");preview.id="miraAttachmentPreview";preview.className="attachment-preview";preview.hidden=true;document.querySelector(".composer").prepend(preview);
  const render=()=>{preview.innerHTML="";pending.forEach((f,i)=>{const chip=document.createElement("span");chip.className="attachment-chip";chip.textContent="📎 "+f.name;const x=document.createElement("button");x.className="remove-attachment";x.textContent="×";x.onclick=()=>{pending.splice(i,1);render()};chip.append(x);preview.append(chip)});preview.hidden=!pending.length};
  input.onchange=async()=>{for(const f of [...input.files]){if(pending.length>=4){toast("Attach up to four files.");break}if(f.size>8*1024*1024){toast(f.name+" is over 8 MB.");continue}if(!["image/jpeg","image/png","image/webp","application/pdf","text/plain"].includes(f.type)){toast("Unsupported file: "+f.name);continue}const url=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(f)});pending.push({name:f.name,mime_type:f.type,data:String(url).split(",")[1]})}render();input.value=""};
 }
 window.fetch=async(input,init={})=>{if(String(input).includes("/api/chat")&&init.body){try{const body=JSON.parse(init.body);body.web_search=false;body.memory=settings.memory;body.personality=settings.personality;if(pending.length)body.attachments=pending;const response=await nativeFetch(input,{...init,body:JSON.stringify(body)});if(pending.length){pending=[];const box=$("miraAttachmentPreview");if(box){box.innerHTML="";box.hidden=true}}return response}catch(e){if(e instanceof SyntaxError)return nativeFetch(input,init);throw e}}return nativeFetch(input,init)};
 function init(){theme();const dialog=settingsDialog(),controls=document.querySelector(".topbar-controls");controls.append(makeButton("☼","Switch theme",()=>{settings.theme=settings.theme==="dark"?"light":"dark";persist();theme()}),makeButton("⚙","Settings",()=>dialog.showModal()),makeButton("⇩","Export all chats",exportChat),makeButton("⇧","Import chats",importChats));attachments();const clear=makeButton("Clear local chat","Delete conversation history on this device",()=>{if(confirm("Delete conversation history saved on this device?")){localStorage.removeItem("mira-ai-chat-v2");location.reload()}});clear.className="secondary-action clear-chat";document.querySelector(".sidebar-bottom")?.prepend(clear)}
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();