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
})();
