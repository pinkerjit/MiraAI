(() => {
 const $ = id => document.getElementById(id);
 const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 async function loadStatus(){
  try{
   const r=await fetch("/api/language/status"); if(!r.ok) throw new Error("Status unavailable"); const s=await r.json(); const d=s.dataset||{};
   $("metrics").innerHTML=[["word","Words"],["phrase","Phrases"],["sentence","Sentences"],["reviewed","Reviewed"]].map(([k,l])=>'<div class="metric"><strong>'+Number(d[k]||0).toLocaleString()+'</strong><span>'+l+'</span></div>').join("");
   $("datasetNote").textContent=Number(d.total||0).toLocaleString()+" total records · "+Math.max(0,30000-Number(d.total||0)).toLocaleString()+" remaining toward the 30,000-entry target. Counts are read from the live database.";
   const items=[["Translation",s.translation||"unknown"],["Dedicated Meitei model",s.dedicated_model_configured?"Configured":"Not configured"],["Script conversion",s.script_conversion||"unknown"],["OCR",s.ocr||"unknown"],["Native-speaker evaluation",s.native_speaker_evaluation||"unknown"]];
   $("capabilities").innerHTML=items.map(([k,v])=>'<div class="status-line"><span>'+esc(k)+'</span><strong>'+esc(v)+'</strong></div>').join("");
  }catch(e){$("datasetNote").textContent=e.message;$("capabilities").textContent="Could not load status.";}
 }
 $("run").addEventListener("click",async()=>{
  const text=$("inputText").value.trim(); if(!text){$("method").textContent="Enter text first.";return;}
  $("run").disabled=true;$("run").textContent="Working…";$("result").textContent="Processing…";$("method").textContent="";
  try{
   const response=await fetch("/api/language/translate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text,task:$("task").value,source_script:$("source").value,target_script:$("target").value,dialect:$("dialect").value})});
   const data=await response.json(); if(!response.ok) throw new Error(data.detail||"Request failed");
   $("result").textContent=data.result||"No result returned";
   $("method").textContent="Method: "+(data.method||"local model suggestion")+(data.review_status?" · Review: "+data.review_status:"")+(data.source?" · Source: "+data.source:"")+(data.license?" · License: "+data.license:"")+". Treat generated suggestions as unverified.";
  }catch(e){$("result").textContent=e.message;$("method").textContent="No fabricated fallback was used.";}
  finally{$("run").disabled=false;$("run").textContent="Run";}
 });
 $("clear").addEventListener("click",()=>{$("inputText").value="";$("result").textContent="Your result will appear here.";$("method").textContent="";});
 $("copy").addEventListener("click",async()=>{try{await navigator.clipboard.writeText($("result").textContent);$("method").textContent="Result copied.";}catch{$("method").textContent="Copy is unavailable in this browser context.";}});
 loadStatus();
})();