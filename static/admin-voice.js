(() => {
 const $=id=>document.getElementById(id);
 let recorder=null,chunks=[],stream=null;
 const status=$("adminRecordStatus");
 if(!$("adminRecord"))return;
 $("adminRecord").onclick=async()=>{
  if(recorder&&recorder.state==="recording"){recorder.stop();$("adminRecord").textContent="🎙 Start recording";status.textContent="Transcribing locally…";return}
  try{
   stream=await navigator.mediaDevices.getUserMedia({audio:true});
   const mime=MediaRecorder.isTypeSupported("audio/mp4")?"audio/mp4":"audio/webm";
   recorder=new MediaRecorder(stream,{mimeType:mime});chunks=[];
   recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
   recorder.onstop=async()=>{
    stream.getTracks().forEach(t=>t.stop());
    const blob=new Blob(chunks,{type:recorder.mimeType}),fd=new FormData();
    fd.append("file",blob,"admin-sample."+ (recorder.mimeType.includes("mp4")?"m4a":"webm"));
    try{const r=await fetch("/api/voice/transcribe",{method:"POST",body:fd});const d=await r.json();if(!r.ok)throw Error(d.detail||"Transcription failed");$("adminTranscript").value=d.text||"";status.textContent="Detected: "+(d.language||"unknown")+" · local model "+d.model}
    catch(e){status.textContent=e.message}
   };
   recorder.start();$("adminRecord").textContent="■ Stop recording";status.textContent="Recording…";
  }catch(e){status.textContent=e.message}
 };
 $("useTranscript").onclick=()=>{const tab=document.querySelector('[data-tab="corpus"]');tab?.click();$("newRecord").click();$("transcript").value=$("adminTranscript").value};
 $("adminSpeak").onclick=async()=>{
  const b=$("adminSpeak"),s=$("adminSpeakStatus");b.disabled=true;s.textContent="Generating on this computer…";
  try{const r=await fetch("/api/voice/speak",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:$("adminSpeakText").value})});if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(d.detail||"Speech failed")}const url=URL.createObjectURL(await r.blob()),audio=new Audio(url);audio.onended=()=>URL.revokeObjectURL(url);await audio.play();s.textContent="Playing local voice"}
  catch(e){s.textContent=e.message}finally{b.disabled=false}
 };

 const csrf=()=>{const item=document.cookie.split("; ").find(x=>x.startsWith("mira_admin_csrf="));return item?decodeURIComponent(item.split("=").slice(1).join("=")):""};

 const evalStatus=$("voiceEvalStatus"),evalAudio=$("voiceEvalAudio");
 let evalAudioUrl=null;
 $("voiceEvalGenerate").onclick=async()=>{
  const b=$("voiceEvalGenerate");b.disabled=true;evalStatus.textContent="Generating locally…";
  try{
   const r=await fetch("/api/voice/speak",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:$("voiceEvalText").value,provider:"parler",language:"mni",speaker:$("voiceEvalSpeaker").value,speed:"1",pitch:"1"})});
   if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(d.detail||"Speech generation failed")}
   if(evalAudioUrl)URL.revokeObjectURL(evalAudioUrl);
   evalAudioUrl=URL.createObjectURL(await r.blob());evalAudio.src=evalAudioUrl;evalAudio.hidden=false;
   evalStatus.textContent="Generated. Listen and score the sample.";
  }catch(e){evalStatus.textContent=e.message}
  finally{b.disabled=false}
 };
 async function loadVoiceEvaluations(){
  try{const r=await fetch("/api/admin/voice-evaluations",{credentials:"same-origin"});if(!r.ok)throw Error("Could not load evaluations");
   const rows=await r.json(),list=$("voiceEvalList");list.innerHTML="";
   rows.forEach(x=>{const card=document.createElement("article");card.className="entry";const title=document.createElement("h3");title.textContent=x.speaker_profile+" · "+x.created_at;
    const p=document.createElement("p");p.textContent="Clarity "+x.intelligibility+"/5 · Pronunciation "+x.pronunciation+"/5 · Naturalness "+x.naturalness+"/5";
    const sample=document.createElement("p");sample.textContent=x.sample_text;
    const note=document.createElement("small");note.textContent=(x.reviewer_code||"Anonymous reviewer")+" · "+(x.notes||"No notes");
    card.append(title,p,sample,note);list.append(card);
   });if(!rows.length)list.textContent="No evaluations yet.";
  }catch(e){$("voiceEvalList").textContent=e.message}
 }
 $("voiceEvalSave").onclick=async()=>{
  const status=$("voiceEvalSaveStatus");
  if(!$("voiceEvalConsent").checked){status.textContent="Please consent before saving these ratings.";return}
  try{const r=await fetch("/api/admin/voice-evaluations",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf()},body:JSON.stringify({
   sample_text:$("voiceEvalText").value,model_name:$("voiceEvalModel").value,speaker_profile:$("voiceEvalSpeaker").value,
   intelligibility:Number($("voiceEvalIntelligibility").value),pronunciation:Number($("voiceEvalPronunciation").value),
   naturalness:Number($("voiceEvalNaturalness").value),reviewer_code:$("voiceEvalReviewer").value,
   notes:$("voiceEvalNotes").value,consent:true
  })});const d=await r.json();if(!r.ok)throw Error(d.detail||"Could not save evaluation");
   status.textContent="Evaluation saved. Thank you."; $("voiceEvalConsent").checked=false;$("voiceEvalNotes").value="";await window.addEventListener("mira:voice-tab-open",loadVoiceEvaluations);
  }catch(e){status.textContent=e.message}
 };
 loadVoiceEvaluations();
})();
