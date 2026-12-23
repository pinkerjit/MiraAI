const $ = (id) => document.getElementById(id);
const messagesEl = $("messages");
const promptEl = $("prompt");
let history = [];
let recognition = null;
let listening = false;

function addMessage(role, content, speakable = false) {
  $("welcome").style.display = "none";
  const row = document.createElement("div");
  row.className = `message ${role}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "Y" : "✦";
  const bodyWrap = document.createElement("div");
  bodyWrap.className = "message-body";
  const text = document.createElement("div");
  text.textContent = content;
  bodyWrap.appendChild(text);
  if (role === "assistant" && speakable) {
    const actions = document.createElement("div");
    actions.className = "message-actions";
    const play = document.createElement("button");
    play.className = "mini-btn";
    play.textContent = "▶ Listen";
    play.onclick = () => speak(content, play);
    actions.appendChild(play);
    bodyWrap.appendChild(actions);
  }
  row.append(avatar, bodyWrap);
  messagesEl.appendChild(row);
  row.scrollIntoView({behavior:"smooth", block:"end"});
  return row;
}
function setBusy(busy) {
  $("sendBtn").disabled = busy;
  $("sendBtn").textContent = busy ? "…" : "↑";
}
async function sendMessage(text) {
  text = text.trim();
  if (!text || $("sendBtn").disabled) return;
  addMessage("user", text);
  history.push({role:"user", content:text});
  promptEl.value = "";
  promptEl.style.height = "auto";
  setBusy(true);
  const waiting = addMessage("assistant", "Thinking…");
  waiting.querySelector(".message-body").classList.add("typing");
  try {
    const response = await fetch("/api/chat", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({messages:history, language:$("language").value})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not reach the AI model.");
    waiting.remove();
    history.push({role:"assistant", content:data.reply});
    addMessage("assistant", data.reply, true);
    if ($("autoSpeak").checked) speak(data.reply);
  } catch (err) {
    waiting.remove();
    addMessage("assistant", `I couldn't connect: ${err.message}\n\nCheck that Ollama is running and the selected model has been downloaded.`);
  } finally {
    setBusy(false);
    promptEl.focus();
  }
}
async function speak(text, button) {
  const voiceByLang = {"English":"af_heart","Hindi":"hf_alpha","Spanish":"ef_dora","French":"ff_siwis","Japanese":"jf_alpha","Mandarin Chinese":"zf_xiaobei","Italian":"if_sara","Portuguese":"pf_dora"};
  const selected = $("language").value;
  const voice = voiceByLang[selected] || "af_heart";
  if (button) { button.disabled = true; button.textContent = "Generating…"; }
  try {
    const response = await fetch("/api/tts", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({text, voice})
    });
    if (!response.ok) {
      const err = await response.json().catch(()=>({}));
      throw new Error(err.detail || "Kokoro TTS is unavailable.");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    audio.onended = () => URL.revokeObjectURL(url);
    await audio.play();
  } catch (err) {
    if ("speechSynthesis" in window) {
      const utterance = new SpeechSynthesisUtterance(text);
      const langMap = {"English":"en-US","Hindi":"hi-IN","Spanish":"es-ES","French":"fr-FR","Japanese":"ja-JP","Mandarin Chinese":"zh-CN","Italian":"it-IT","Portuguese":"pt-BR"};
      utterance.lang = langMap[selected] || "en-US";
      speechSynthesis.speak(utterance);
      $("micHint").textContent = "Using browser voice fallback";
    } else { alert(err.message); }
  } finally {
    if (button) { button.disabled = false; button.textContent = "▶ Listen"; }
  }
}
$("sendBtn").addEventListener("click", () => sendMessage(promptEl.value));
promptEl.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(promptEl.value); }
});
promptEl.addEventListener("input", () => {
  promptEl.style.height = "auto";
  promptEl.style.height = Math.min(promptEl.scrollHeight, 180) + "px";
});
function newChat() {
  history = [];
  messagesEl.innerHTML = "";
  $("welcome").style.display = "";
  promptEl.value = "";
  promptEl.focus();
}
$("newChat").onclick = newChat;
$("mobileNew").onclick = newChat;
document.querySelectorAll(".suggestion").forEach(btn => btn.onclick = () => sendMessage(btn.dataset.prompt));

function initSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    $("micHint").textContent = "Voice input not supported in this browser";
    $("micBtn").disabled = true;
    return;
  }
  recognition = new SpeechRecognition();
  recognition.interimResults = true;
  recognition.continuous = false;
  recognition.onresult = event => {
    let finalText = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const transcript = event.results[i][0].transcript;
      if (event.results[i].isFinal) finalText += transcript;
    }
    if (finalText) promptEl.value = (promptEl.value + " " + finalText).trim();
  };
  recognition.onend = () => {
    listening = false;
    $("micBtn").classList.remove("listening");
    $("micHint").textContent = "Use microphone";
  };
  recognition.onerror = e => {
    $("micHint").textContent = e.error === "not-allowed" ? "Allow microphone access" : `Mic: ${e.error}`;
  };
}
$("micBtn").onclick = () => {
  if (!recognition) return;
  if (listening) { recognition.stop(); return; }
  const lang = $("language").value;
  const map = {"English":"en-US","Hindi":"hi-IN","Spanish":"es-ES","French":"fr-FR","Japanese":"ja-JP","Mandarin Chinese":"zh-CN","Italian":"it-IT","Portuguese":"pt-BR"};
  recognition.lang = map[lang] || navigator.language || "en-US";
  listening = true;
  $("micBtn").classList.add("listening");
  $("micHint").textContent = "Listening…";
  recognition.start();
};
initSpeechRecognition();
async function checkStatus() {
  try {
    const r = await fetch("/api/health");
    const s = await r.json();
    const ready = s.ollama === "connected" && s.model_available;
    $("statusDot").classList.toggle("ok", ready);
    $("statusText").textContent = ready ? (s.tts === "connected" ? "AI and voice ready" : "AI ready · browser voice fallback") : "AI model not ready";
  } catch { $("statusText").textContent = "Backend unavailable"; }
}
checkStatus();