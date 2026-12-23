(() => {
 const $ = id => document.getElementById(id);
 let ocrOriginalText = null;
 function setOcrResult(text){ ocrOriginalText=String(text??""); $("ocrResult").value=ocrOriginalText; updateOcrReview(); }
 function updateOcrReview(){
  const current=$("ocrResult").value;
  const changed=ocrOriginalText!==null && current!==ocrOriginalText;
  $("ocrReviewStatus").textContent=ocrOriginalText===null?"No OCR result yet.":(changed?"Edited · original OCR preserved · review before translation.":"Unchanged · original OCR preserved.");
  $("ocrCompare").disabled=ocrOriginalText===null;
  $("ocrReset").disabled=ocrOriginalText===null;
  $("ocrDownload").disabled=ocrOriginalText===null;
  $("ocrUse").disabled=ocrOriginalText===null || !current.trim();
 }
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

 const convertSource=$("convertSource"), convertTarget=$("convertTarget");
 function syncConversionDirection(){
  convertTarget.value=convertSource.value==="Meitei Mayek"?"Bengali script":"Meitei Mayek";
 }
 convertSource.addEventListener("change",syncConversionDirection);
 convertTarget.addEventListener("change",()=>{convertSource.value=convertTarget.value==="Meitei Mayek"?"Bengali script":"Meitei Mayek";});
 $("convertRun").addEventListener("click",async()=>{
  const text=$("convertInput").value.trim(); if(!text){$("convertNotice").textContent="Enter text first.";return;}
  $("convertRun").disabled=true;$("convertRun").textContent="Converting…";
  try{
   const response=await fetch("/api/language/convert-script",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text,source_script:convertSource.value,target_script:convertTarget.value})});
   const data=await response.json();if(!response.ok)throw new Error(data.detail||"Conversion failed");
   $("convertResult").textContent=data.result;
   $("convertNotice").textContent=data.warning+(data.unsupported_characters?.length?" Unsupported/preserved characters: "+data.unsupported_characters.join(" "):" No unsupported characters detected by this limited table.");
  }catch(e){$("convertResult").textContent=e.message;$("convertNotice").textContent="No guessed fallback was used.";}
  finally{$("convertRun").disabled=false;$("convertRun").textContent="Convert script";}
 });

 $("ocrRun").addEventListener("click",async()=>{
  const file=$("ocrImage").files?.[0];if(!file){$("ocrNotice").textContent="Choose an image first.";return;}
  if(file.size>10*1024*1024){$("ocrNotice").textContent="Image exceeds the 10 MB limit.";return;}
  const form=new FormData();form.append("file",file);form.append("script",$("ocrScript").value);
  $("ocrRun").disabled=true;$("ocrRun").textContent="Extracting…";$("ocrNotice").textContent="Sending image to the configured OCR model…";
  try{
   const response=await fetch("/api/language/ocr",{method:"POST",body:form});const data=await response.json();
   if(!response.ok)throw new Error(data.detail||"OCR failed");
   setOcrResult(data.text);
   $("ocrNotice").textContent=data.warning+(data.confidence!==null&&data.confidence!==undefined?" Confidence: "+data.confidence:"");
  }catch(e){$("ocrNotice").textContent=e.message;}
  finally{$("ocrRun").disabled=false;$("ocrRun").textContent="Extract text";}
 });
 $("ocrFullPage").addEventListener("click",async()=>{
  const file=$("ocrImage").files?.[0];if(!file){$("ocrNotice").textContent="Choose a page image first.";return;}
  if(file.size>10*1024*1024){$("ocrNotice").textContent="Image exceeds the 10 MB limit.";return;}
  const form=new FormData();form.append("file",file);form.append("script",$("ocrScript").value);
  $("ocrFullPage").disabled=true;$("ocrFullPage").textContent="Scanning…";$("ocrNotice").textContent="Detecting text regions, then recognising each word. This can take several minutes on CPU.";
  try{
   const response=await fetch("/api/language/ocr/full-page",{method:"POST",body:form});const data=await response.json();
   if(!response.ok)throw new Error(data.detail||"Full-page OCR failed");
   setOcrResult(data.text);
   $("ocrNotice").textContent=data.warning+" Detected regions: "+data.detected_words+" · Recognised words: "+data.recognised_words+" · Lines: "+data.lines.length;
  }catch(e){$("ocrNotice").textContent=e.message;}
  finally{$("ocrFullPage").disabled=false;$("ocrFullPage").textContent="Scan full page";}
 });
 $("ocrPdf").addEventListener("click",async()=>{
  const file=$("ocrImage").files?.[0];if(!file){$("ocrNotice").textContent="Choose a PDF first.";return;}
  if(file.type!=="application/pdf"){ $("ocrNotice").textContent="Select a PDF document for this action.";return;}
  if(file.size>10*1024*1024){$("ocrNotice").textContent="PDF exceeds the 10 MB limit.";return;}
  const form=new FormData();form.append("file",file);form.append("script",$("ocrScript").value);
  $("ocrPdf").disabled=true;$("ocrPdf").textContent="Scanning PDF…";$("ocrNotice").textContent="Rendering pages and recognising text. This may take several minutes.";
  try{
   const response=await fetch("/api/language/ocr/pdf",{method:"POST",body:form});const data=await response.json();
   if(!response.ok)throw new Error(data.detail||"PDF OCR failed");
   setOcrResult(data.text);
   $("ocrNotice").textContent=data.warning+" Pages: "+data.page_count+" · Detected regions: "+data.detected_words+" · Recognised words: "+data.recognised_words;
  }catch(e){$("ocrNotice").textContent=e.message;}
  finally{$("ocrPdf").disabled=false;$("ocrPdf").textContent="Scan PDF";}
 });
 $("ocrResult").addEventListener("input",updateOcrReview);
 $("ocrReset").addEventListener("click",()=>{if(ocrOriginalText===null)return;$("ocrResult").value=ocrOriginalText;updateOcrReview();$("ocrNotice").textContent="Restored the original OCR text.";});
 $("ocrCompare").addEventListener("click",()=>{if(ocrOriginalText===null)return;$("ocrOriginal").textContent=ocrOriginalText;$("ocrReviewed").textContent=$("ocrResult").value;$("ocrComparison").hidden=false;});
 $("ocrDownload").addEventListener("click",()=>{if(ocrOriginalText===null)return;const blob=new Blob([$("ocrResult").value],{type:"text/plain;charset=utf-8"});const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="mira-meitei-ocr-reviewed.txt";a.click();URL.revokeObjectURL(url);});
 $("ocrUse").addEventListener("click",()=>{
  if(ocrOriginalText===null || !$("ocrResult").value.trim()){ $("ocrNotice").textContent="Run OCR and review the recognised text first.";return; }
  $("inputText").value=$("ocrResult").value;
  $("source").value=$("ocrScript").value==="auto"?"auto":$("ocrScript").value;
  $("task").value="translate";
  $("inputText").focus();
  $("method").textContent="OCR text copied into the translation workspace. Review it before translating.";
  window.scrollTo({top:0,behavior:"smooth"});
 });
 updateOcrReview();
 loadStatus();
})();