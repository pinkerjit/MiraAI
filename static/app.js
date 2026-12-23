const $ = (id) => document.getElementById(id);
const messagesEl = $("messages");
const promptEl = $("prompt");
const STORAGE_KEY = "mira-ai-chat-v2";
let history = [];
let recognition = null;
let listening = false;
let autoSpeak = true;
let currentUtterance = null;

function loadHistory() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    if (Array.isArray(saved)) history = saved.filter(m => ["user","assistant"].includes(m.role) && typeof m.content === "string").slice(-60);
  } catch { history = []; }
  if (history.length) {
    $("welcome").hidden = true;
    history.forEach(m => renderMessage(m.role, m.content));
  }
}
function saveHistory() {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(history.slice(-60))); } catch {}
}
function renderMessage(role, content) {
  const row = document.createElement("div");
  row.className = `message ${role}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "Y" : "✦";
  const body = document.createElement("div");
  body.className = "message-body";
  const text = document.createElement("div");
  text.textContent = content;
  body.appendChild(text);
  if (role === "assistant") {
    const actions = document.createElement("div");
    actions.className = "message-actions";
    const play = document.createElement("button");
    play.className = "mini-button";
    play.textContent = "▶ Listen";
    play.type = "button";
    play.addEventListener("click", () => speak(content));
    actions.appendChild(play);
    body.appendChild(actions);
  }
  row.append(avatar, body);
  messagesEl.appendChild(row);
  $("conversation").scrollTop = $("conversation").scrollHeight;
  return row;
}
function addMessage(role, content) {
  if (role === "user") $("welcome").hidden = true;
  return renderMessage(role, content);
}
function setBusy(busy) {
  $("sendBtn").disabled = busy;
  $("sendBtn").textContent = busy ? "…" : "↑";
}
async function sendMessage(rawText) {
  const text = rawText.trim();
  if (!text || $("sendBtn").disabled) return;
  speechSynthesis?.cancel?.();
  addMessage("user", text);
  history.push({role:"user", content:text});
  saveHistory();
  promptEl.value = "";
  promptEl.style.height = "auto";
  setBusy(true);
  const waiting = addMessage("assistant", "Mira is thinking…");
  waiting.querySelector(".message-body").classList.add("typing");
  try {
    const response = await fetch("/api/chat", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({messages:history.slice(-30), language:$("language").value})
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "Mira could not get a response.");
    waiting.remove();
    history.push({role:"assistant", content:data.reply});
    saveHistory();
    addMessage("assistant", data.reply);
    if (autoSpeak) speak(data.reply);
  } catch (error) {
    waiting.remove();
    addMessage("assistant", `I couldn't connect: ${error.message}`);
  } finally {
    setBusy(false);
    promptEl.focus();
  }
}
function speak(text) {
  if (!("speechSynthesis" in window)) {
    $("micHint").textContent = "Speech output is not supported in this browser.";
    return;
  }
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  const langMap = {
    "English":"en-US","Hindi":"hi-IN","Manipuri":"mni-IN","Bengali":"bn-IN",
    "Assamese":"as-IN","Spanish":"es-ES","French":"fr-FR","Japanese":"ja-JP",
    "Mandarin Chinese":"zh-CN"
  };
  const selected = $("language").value;
  utterance.lang = langMap[selected] || (selected === "auto" ? navigator.language : "en-US");
  utterance.rate = 1;
  utterance.pitch = 1;
  currentUtterance = utterance;
  utterance.onstart = () => $("stopSpeak").hidden = false;
  utterance.onend = utterance.onerror = () => {
    $("stopSpeak").hidden = true;
    currentUtterance = null;
  };
  speechSynthesis.speak(utterance);
}
$("stopSpeak").addEventListener("click", () => {
  speechSynthesis?.cancel?.();
  $("stopSpeak").hidden = true;
});
$("voiceToggle").addEventListener("click", () => {
  autoSpeak = !autoSpeak;
  $("voiceToggle").classList.toggle("active", autoSpeak);
  $("voiceToggle").setAttribute("aria-pressed", String(autoSpeak));
  $("voiceToggle").lastElementChild.textContent = autoSpeak ? "Voice on" : "Voice off";
  if (!autoSpeak) speechSynthesis?.cancel?.();
});
$("sendBtn").addEventListener("click", () => sendMessage(promptEl.value));
promptEl.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendMessage(promptEl.value);
  }
});
promptEl.addEventListener("input", () => {
  promptEl.style.height = "auto";
  promptEl.style.height = Math.min(promptEl.scrollHeight, 160) + "px";
});
function newChat() {
  history = [];
  saveHistory();
  messagesEl.innerHTML = "";
  $("welcome").hidden = false;
  promptEl.value = "";
  speechSynthesis?.cancel?.();
  promptEl.focus();
}
$("newChat").addEventListener("click", newChat);
$("mobileNew").addEventListener("click", newChat);
document.querySelectorAll(".suggestion").forEach(button => {
  button.addEventListener("click", () => sendMessage(button.dataset.prompt));
});
function setupSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    $("micHint").textContent = "Use your iPhone keyboard's dictation if unavailable";
    $("micBtn").title = "Speech recognition is not available in this browser";
    return;
  }
  recognition = new SpeechRecognition();
  recognition.interimResults = true;
  recognition.continuous = false;
  recognition.onresult = event => {
    let finalText = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (event.results[i].isFinal) finalText += event.results[i][0].transcript;
    }
    if (finalText) {
      promptEl.value = (promptEl.value + " " + finalText).trim();
      promptEl.dispatchEvent(new Event("input"));
    }
  };
  recognition.onend = () => {
    listening = false;
    $("micBtn").classList.remove("listening");
    $("micHint").textContent = "Tap to talk";
  };
  recognition.onerror = event => {
    listening = false;
    $("micBtn").classList.remove("listening");
    $("micHint").textContent = event.error === "not-allowed" ? "Allow microphone access" : "Voice input unavailable";
  };
}
$("micBtn").addEventListener("click", () => {
  if (!recognition) {
    $("micHint").textContent = "Tap the keyboard microphone for dictation";
    promptEl.focus();
    return;
  }
  if (listening) { recognition.stop(); return; }
  const langMap = {"English":"en-US","Hindi":"hi-IN","Manipuri":"mni-IN","Bengali":"bn-IN","Assamese":"as-IN","Spanish":"es-ES","French":"fr-FR","Japanese":"ja-JP","Mandarin Chinese":"zh-CN"};
  recognition.lang = langMap[$("language").value] || navigator.language || "en-US";
  listening = true;
  $("micBtn").classList.add("listening");
  $("micHint").textContent = "Listening…";
  try { recognition.start(); } catch {
    listening = false;
    $("micBtn").classList.remove("listening");
    $("micHint").textContent = "Please try the microphone again";
  }
});
async function checkStatus() {
  try {
    const response = await fetch("/api/health");
    const status = await response.json();
    const ready = status.configured === true;
    $("statusDot").classList.toggle("ok", ready);
    $("statusText").textContent = ready ? `Connected · ${status.model}` : "Gemini key needed";
  } catch {
    $("statusText").textContent = "Backend unavailable";
  }
}
loadHistory();
setupSpeechRecognition();
checkStatus();
if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
}
