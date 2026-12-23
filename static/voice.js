(() => {
 const $=id=>document.getElementById(id);
 const composer=document.querySelector(".composer-left");
 if(!composer) return;
 const mic=document.createElement("button");
 mic.type="button";mic.className="mic-button";mic.id="miraMic";mic.textContent="🎙";mic.title="Record speech and transcribe locally";
 const hint=document.createElement("span");hint.className="mic-hint";hint.id="miraMicHint";hint.textContent="Voice stays on your computer";
 composer.append(mic,hint);
 let recorder=null,chunks=[],stream=null;
 const setHint=t=>hint.textContent=t;
 mic.addEventListener("click",async()=>{
   if(recorder&&recorder.state==="recording"){recorder.stop();mic.classList.remove("listening");mic.textContent="🎙";setHint("Transcribing locally…");return;}
   if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder){setHint("This browser does not support recording.");return;}
   try{
     stream=await navigator.mediaDevices.getUserMedia({audio:true});
     const mime=MediaRecorder.isTypeSupported("audio/mp4")?"audio/mp4":(MediaRecorder.isTypeSupported("audio/webm;codecs=opus")?"audio/webm;codecs=opus":"");
     recorder=new MediaRecorder(stream,mime?{mimeType:mime}:undefined);chunks=[];
     recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
     recorder.onstop=async()=>{
       stream.getTracks().forEach(t=>t.stop());
       const type=recorder.mimeType||"audio/webm",blob=new Blob(chunks,{type});
       const ext=type.includes("mp4")?"m4a":type.includes("wav")?"wav":"webm";
       const fd=new FormData();fd.append("file",blob,"mira-recording."+ext);
       const selected=$("language")?.value||"auto";
       const lang=selected==="English"?"en":selected==="Hindi"?"hi":selected==="Manipuri"?"auto":"auto";
       fd.append("language",lang);
       try{
         const r=await fetch("/api/voice/transcribe",{method:"POST",body:fd});
         const data=await r.json();if(!r.ok)throw Error(data.detail||"Transcription failed.");
         if(data.text){$("prompt").value=($("prompt").value+" "+data.text).trim();$("prompt").dispatchEvent(new Event("input"));$("prompt").focus();setHint("Added transcription · "+(data.language||"detected"));}
         else setHint("No speech detected. Try again.");
       }catch(e){setHint(e.message)}
     };
     recorder.start();mic.classList.add("listening");mic.textContent="■";setHint("Recording… tap ■ to stop");
   }catch(e){setHint(e.name==="NotAllowedError"?"Allow microphone access in Safari settings.":e.message)}
 });
 document.addEventListener("click",async e=>{
   const b=e.target.closest(".mira-speak");if(!b)return;
   const text=b.dataset.text||"";if(!text)return;
   b.disabled=true;b.textContent="…";
   try{
     const r=await fetch("/api/voice/speak",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text})});
     if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(d.detail||"Voice generation failed.");}
     const audio=new Audio(URL.createObjectURL(await r.blob()));audio.onended=()=>URL.revokeObjectURL(audio.src);await audio.play();
     b.textContent="▶";setHint("Playing local voice");
   }catch(err){b.textContent="🔊";setHint(err.message)}
   finally{b.disabled=false}
 });
})();
