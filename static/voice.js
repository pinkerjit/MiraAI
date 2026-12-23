(() => {
  const $ = (id) => document.getElementById(id);
  const composer = document.querySelector(".composer-left");
  if (!composer) return;

  const mic = document.createElement("button");
  mic.type = "button"; mic.className = "mic-button"; mic.id = "miraMic";
  mic.textContent = "🎙"; mic.title = "Record speech and transcribe locally";
  const voiceMode = document.createElement("button");
  voiceMode.type = "button"; voiceMode.className = "mini-button"; voiceMode.id = "miraVoiceMode";
  voiceMode.textContent = "Voice conversation: Off"; voiceMode.setAttribute("aria-pressed", "false");
  const hint = document.createElement("span");
  hint.className = "mic-hint"; hint.id = "miraMicHint";
  hint.textContent = "Voice stays on your computer";
  const voiceSelect = document.createElement("select");
  voiceSelect.id = "miraVoiceChoice"; voiceSelect.className = "voice-select";
  voiceSelect.setAttribute("aria-label", "Voice output");
  voiceSelect.add(new Option("Mira local Piper", "piper"));
  voiceSelect.add(new Option("Device voice", "system"));
  voiceSelect.add(new Option("Indic Parler · Meitei", "parler"));
  const speed = document.createElement("select");
  speed.id = "miraVoiceSpeed"; speed.className = "voice-select";
  speed.setAttribute("aria-label", "Voice speed");
  [["0.8","0.8×"],["1","1×"],["1.2","1.2×"],["1.5","1.5×"]].forEach(([v,l])=>speed.add(new Option(l,v)));
  speed.value = "1";
  const pitch = document.createElement("select");
  pitch.id = "miraVoicePitch"; pitch.className = "voice-select";
  pitch.setAttribute("aria-label", "Device voice pitch");
  [["0.8","Low"],["1","Normal"],["1.2","High"]].forEach(([value,label]) => pitch.add(new Option("Pitch · " + label, value)));
  pitch.value = "1";
  const stop = document.createElement("button");
  stop.type = "button"; stop.className = "mini-button voice-stop";
  stop.id = "miraStopVoice"; stop.textContent = "Stop voice"; stop.hidden = true;
  composer.append(mic, voiceSelect, speed, pitch, voiceMode, stop, hint);

  let recorder = null, chunks = [], stream = null, activeAudio = null, activeUrl = null, activeButton = null;
  let activeUtterance = null, activeController = null, conversationMode = false, autoStarting = false;
  const setHint = (value) => { hint.textContent = value; };
  const releaseAudio = () => {
    if (activeAudio) { activeAudio.pause(); activeAudio.src = ""; activeAudio = null; }
    if (activeUrl) { URL.revokeObjectURL(activeUrl); activeUrl = null; }
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    activeUtterance = null;
    if (activeButton) { activeButton.disabled = false; activeButton.textContent = "🔊 Listen"; activeButton = null; }
    if (activeController) { activeController.abort(); activeController = null; }
    stop.hidden = true;
  };
  stop.addEventListener("click", () => { releaseAudio(); setHint("Voice stopped."); });

  async function startRecording() {
    if (!conversationMode || autoStarting || (recorder && recorder.state === "recording")) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setHint("This browser does not support recording."); conversationMode = false; updateVoiceMode(); return;
    }
    autoStarting = true;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!conversationMode) { stream.getTracks().forEach(track => track.stop()); return; }
      const mime = MediaRecorder.isTypeSupported("audio/mp4") ? "audio/mp4" :
        (MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "");
      recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      chunks = [];
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onstop = async () => {
        if (stream) { stream.getTracks().forEach(track => track.stop()); stream = null; }
        const type = recorder.mimeType || "audio/webm";
        const blob = new Blob(chunks, { type });
        const ext = type.includes("mp4") ? "m4a" : type.includes("wav") ? "wav" : "webm";
        const data = new FormData(); data.append("file", blob, "mira-recording." + ext);
        const selected = $("language")?.value || "auto";
        data.append("language", selected === "English" ? "en" : selected === "Hindi" ? "hi" : selected === "Manipuri" ? "mni" : "auto");
        try {
          const response = await fetch("/api/voice/transcribe", { method: "POST", body: data });
          const result = await response.json();
          if (!response.ok) throw Error(result.detail || "Transcription failed.");
          if (result.text) {
            if (conversationMode && window.MiraVoice?.send) {
              setHint("You said: " + result.text.slice(0, 90));
              window.MiraVoice.send(result.text);
            } else {
              $("prompt").value = ($("prompt").value + " " + result.text).trim();
              $("prompt").dispatchEvent(new Event("input")); $("prompt").focus();
              setHint("Added transcription · " + (result.language || "detected"));
            }
          } else {
            setHint("No speech detected. Listening again…");
            if (conversationMode) startRecording();
          }
        } catch (error) { setHint(error.message); if (conversationMode) setTimeout(startRecording, 1200); }
      };
      recorder.start(); mic.classList.add("listening"); mic.textContent = "■";
      setHint("Listening… tap ■ to finish your turn");
    } catch (error) {
      setHint(error.name === "NotAllowedError" ? "Allow microphone access to use voice conversation." : error.message);
      conversationMode = false; updateVoiceMode();
    } finally { autoStarting = false; }
  }
  function updateVoiceMode() {
    voiceMode.textContent = "Voice conversation: " + (conversationMode ? "On" : "Off");
    voiceMode.setAttribute("aria-pressed", String(conversationMode));
    voiceMode.classList.toggle("active", conversationMode);
  }
  voiceMode.addEventListener("click", () => {
    conversationMode = !conversationMode; updateVoiceMode();
    if (conversationMode) { setHint("Starting voice conversation…"); startRecording(); }
    else {
      if (recorder && recorder.state === "recording") recorder.stop();
      mic.classList.remove("listening"); mic.textContent = "🎙";
      releaseAudio(); setHint("Voice conversation stopped.");
    }
  });
  mic.addEventListener("click", async () => {
    if (conversationMode) {
      if (recorder && recorder.state === "recording") { recorder.stop(); mic.classList.remove("listening"); mic.textContent = "🎙"; setHint("Processing your turn…"); }
      else startRecording();
      return;
    }
    if (recorder && recorder.state === "recording") {
      recorder.stop(); mic.classList.remove("listening"); mic.textContent = "🎙";
      setHint("Transcribing locally…"); return;
    }
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setHint("This browser does not support recording."); return;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime = MediaRecorder.isTypeSupported("audio/mp4") ? "audio/mp4" :
        (MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "");
      recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      chunks = [];
      recorder.ondataavailable = (event) => { if (event.data.size) chunks.push(event.data); };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        const type = recorder.mimeType || "audio/webm";
        const blob = new Blob(chunks, { type });
        const ext = type.includes("mp4") ? "m4a" : type.includes("wav") ? "wav" : "webm";
        const data = new FormData(); data.append("file", blob, "mira-recording." + ext);
        const selected = $("language")?.value || "auto";
        data.append("language", selected === "English" ? "en" : selected === "Hindi" ? "hi" : selected === "Manipuri" ? "mni" : "auto");
        try {
          const response = await fetch("/api/voice/transcribe", { method: "POST", body: data });
          const result = await response.json();
          if (!response.ok) throw Error(result.detail || "Transcription failed.");
          if (result.text) {
            $("prompt").value = ($("prompt").value + " " + result.text).trim();
            $("prompt").dispatchEvent(new Event("input")); $("prompt").focus();
            setHint("Added transcription · " + (result.language || "detected"));
          } else setHint("No speech detected. Try again.");
        } catch (error) { setHint(error.message); }
      };
      recorder.start(); mic.classList.add("listening"); mic.textContent = "■";
      setHint("Recording… tap ■ to stop");
    } catch (error) {
      setHint(error.name === "NotAllowedError" ? "Allow microphone access in Safari settings." : error.message);
    }
  });

  function speakWithDevice(text, button) {
    if (!("speechSynthesis" in window) || !window.SpeechSynthesisUtterance) {
      throw Error("Device speech is not supported in this browser.");
    }
    const utterance = new SpeechSynthesisUtterance(text);
    const voices = window.speechSynthesis.getVoices();
    const selected = voiceSelect.dataset.voiceURI;
    utterance.voice = voices.find((voice) => voice.voiceURI === selected) || null;
    utterance.rate = Number(speed.value);
    utterance.pitch = Number(pitch.value);
    utterance.onend = () => { activeUtterance = null; stop.hidden = true; button.disabled = false; button.textContent = "🔊 Listen"; setHint("Voice finished."); if (conversationMode) setTimeout(startRecording, 350); };
    utterance.onerror = () => { activeUtterance = null; stop.hidden = true; button.disabled = false; button.textContent = "🔊 Listen"; setHint("Device voice playback failed."); };
    activeUtterance = utterance; stop.hidden = false;
    button.disabled = false; button.textContent = "Speaking…";
    window.speechSynthesis.speak(utterance);
    setHint("Speaking with device voice.");
  }

  document.addEventListener("click", async (event) => {
    const button = event.target.closest(".mira-speak");
    if (!button) return;
    const text = button.dataset.text || "";
    if (!text) return;
    releaseAudio();
    activeButton = button;
    button.disabled = true; button.textContent = "…";
    if (voiceSelect.value === "system") {
      try { speakWithDevice(text, button); }
      catch (error) { button.disabled = false; button.textContent = "🔊 Listen"; setHint(error.message); }
      return;
    }
    activeController = new AbortController(); stop.hidden = false;
    try {
      const response = await fetch("/api/voice/speak", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, provider: voiceSelect.value === "parler" ? "parler" : "piper", language: $("language")?.value === "Manipuri" ? "mni" : "auto", speaker: "Laishram", speed: speed.value, pitch: pitch.value }), signal: activeController.signal
      });
      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        throw Error(result.detail || "Local Piper voice is unavailable. Select Device voice to use an installed voice.");
      }
      activeUrl = URL.createObjectURL(await response.blob());
      activeAudio = new Audio(activeUrl);
      activeAudio.playbackRate = voiceSelect.value === "parler" ? 1 : Number(speed.value);
      activeAudio.onended = () => {
        releaseAudio(); button.disabled = false; button.textContent = "🔊 Listen";
        setHint("Voice finished."); if (conversationMode) setTimeout(startRecording, 350);
      };
      await activeAudio.play();
      button.disabled = false; button.textContent = "Playing…";
      setHint(voiceSelect.value === "parler" ? "Playing local Indic Parler Meitei voice." : "Playing local Piper voice.");
    } catch (error) {
      releaseAudio(); button.disabled = false; button.textContent = "🔊 Listen";
      if (error.name !== "AbortError") setHint(error.message);
    }
  });

  window.addEventListener("mira:assistant-response", (event) => {
    if (!conversationMode || !event.detail?.text) return;
    const buttons = document.querySelectorAll(".mira-speak");
    const button = buttons[buttons.length - 1];
    if (button) button.click(); else setTimeout(startRecording, 500);
  });
  if ("speechSynthesis" in window) {
    const refreshVoices = () => {
      const current = voiceSelect.dataset.voiceURI || "";
      [...voiceSelect.options].slice(2).forEach((option) => option.remove());
      window.speechSynthesis.getVoices().forEach((voice) => {
        const option = new Option("Device · " + voice.name + " (" + voice.lang + ")", "system");
        option.dataset.voiceURI = voice.voiceURI;
        voiceSelect.add(option);
      });
      if (current) voiceSelect.dataset.voiceURI = current;
    };
    voiceSelect.addEventListener("change", () => {
      const option = voiceSelect.selectedOptions[0];
      voiceSelect.dataset.voiceURI = option?.dataset.voiceURI || "";
    });
    window.speechSynthesis.onvoiceschanged = refreshVoices;
    refreshVoices();
  }
  window.addEventListener("beforeunload", releaseAudio);
})();