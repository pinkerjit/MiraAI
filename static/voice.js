(() => {
  const $ = (id) => document.getElementById(id);
  const composer = document.querySelector(".composer-left");
  if (!composer) return;

  const mic = document.createElement("button");
  mic.type = "button"; mic.className = "mic-button"; mic.id = "miraMic";
  mic.textContent = "🎙"; mic.title = "Record speech and transcribe locally";
  const hint = document.createElement("span");
  hint.className = "mic-hint"; hint.id = "miraMicHint";
  hint.textContent = "Voice stays on your computer";
  const voiceSelect = document.createElement("select");
  voiceSelect.id = "miraVoiceChoice"; voiceSelect.className = "voice-select";
  voiceSelect.setAttribute("aria-label", "Voice output");
  voiceSelect.add(new Option("Mira local Piper", "piper"));
  voiceSelect.add(new Option("Device voice", "system"));
  const speed = document.createElement("select");
  speed.id = "miraVoiceSpeed"; speed.className = "voice-select";
  speed.setAttribute("aria-label", "Voice speed");
  [["0.8","0.8×"],["1","1×"],["1.2","1.2×"],["1.5","1.5×"]].forEach(([v,l])=>speed.add(new Option(l,v)));
  speed.value = "1";
  const stop = document.createElement("button");
  stop.type = "button"; stop.className = "mini-button voice-stop";
  stop.id = "miraStopVoice"; stop.textContent = "Stop voice"; stop.hidden = true;
  composer.append(mic, voiceSelect, speed, stop, hint);

  let recorder = null, chunks = [], stream = null, activeAudio = null, activeUrl = null, activeButton = null;
  let activeUtterance = null, activeController = null;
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

  mic.addEventListener("click", async () => {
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
        data.append("language", selected === "English" ? "en" : selected === "Hindi" ? "hi" : "auto");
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
    utterance.onend = () => { activeUtterance = null; stop.hidden = true; button.disabled = false; button.textContent = "🔊 Listen"; setHint("Voice finished."); };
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
        body: JSON.stringify({ text }), signal: activeController.signal
      });
      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        throw Error(result.detail || "Local Piper voice is unavailable. Select Device voice to use an installed voice.");
      }
      activeUrl = URL.createObjectURL(await response.blob());
      activeAudio = new Audio(activeUrl);
      activeAudio.playbackRate = Number(speed.value);
      activeAudio.onended = () => {
        releaseAudio(); button.disabled = false; button.textContent = "🔊 Listen";
        setHint("Voice finished.");
      };
      await activeAudio.play();
      button.disabled = false; button.textContent = "Playing…";
      setHint("Playing local Piper voice.");
    } catch (error) {
      releaseAudio(); button.disabled = false; button.textContent = "🔊 Listen";
      if (error.name !== "AbortError") setHint(error.message);
    }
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