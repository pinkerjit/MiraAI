(() => {
  const $ = (id) => document.getElementById(id);
  const STORAGE_KEY = "mira-conversations-v1";
  const LEGACY_KEY = "mira-ai-chat-v2";
  const messagesEl = $("messages");
  const promptEl = $("prompt");
  let conversations = [];
  let activeId = null;
  let busy = false;
  let activeController = null;
  let activeAnswer = '';

  const makeId = () => (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2));
  const current = () => conversations.find((c) => c.id === activeId);
  const save = () => {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations.slice(0, 100))); }
    catch { toast("Device storage is full. Export chats and remove older conversations."); }
  };
  function toast(message) {
    let el = $("miraToast");
    if (!el) { el = document.createElement("div"); el.id = "miraToast"; el.className = "mira-toast"; document.body.append(el); }
    el.textContent = message; el.classList.add("visible");
    clearTimeout(el.timer); el.timer = setTimeout(() => el.classList.remove("visible"), 2600);
  }
  function titleFor(messages) {
    const first = messages.find((m) => m.role === "user");
    return first ? first.content.replace(/\s+/g, " ").slice(0, 42) : "New conversation";
  }
  function persistActive() {
    const c = current(); if (!c) return;
    c.updatedAt = Date.now(); c.messages = c.messages.slice(-100); save(); renderConversationList();
  }
  function renderConversationList() {
    const list = $("conversationList"); if (!list) return;
    list.replaceChildren();
    conversations.sort((a, b) => b.updatedAt - a.updatedAt);
    const query = $("conversationSearch").value.trim().toLowerCase();
    conversations.filter(c => !query || (c.title + " " + c.messages.map(m => m.content).join(" ")).toLowerCase().includes(query)).forEach((c) => {
      const item = document.createElement("div"); item.className = "conversation-item" + (c.id === activeId ? " active" : "");
      const open = document.createElement("button"); open.type = "button"; open.className = "conversation-open";
      open.textContent = c.title || "New conversation"; open.title = c.title || "New conversation";
      open.onclick = () => selectConversation(c.id);
      const actions = document.createElement("div"); actions.className = "conversation-actions";
      const rename = document.createElement("button"); rename.type = "button"; rename.textContent = "✎"; rename.title = "Rename conversation";
      rename.onclick = () => { const next = prompt("Conversation name", c.title || ""); if (next && next.trim()) { c.title = next.trim().slice(0, 60); save(); renderConversationList(); } };
      const remove = document.createElement("button"); remove.type = "button"; remove.textContent = "×"; remove.title = "Delete conversation";
      remove.onclick = () => { if (!confirm("Delete this conversation from this device?")) return; conversations = conversations.filter((x) => x.id !== c.id); if (activeId === c.id) { activeId = conversations[0]?.id || null; if (!activeId) createConversation(); else showActive(); } save(); renderConversationList(); };
      actions.append(rename, remove); item.append(open, actions); list.append(item);
    });
    $("conversationEmpty").hidden = conversations.length > 0;
  }
  function renderFormattedText(element, content) {
    const parts = content.split(/```([\w+-]*)\n([\s\S]*?)```/g);
    for (let i = 0; i < parts.length; i += 3) {
      if (parts[i]) element.append(document.createTextNode(parts[i]));
      if (i + 2 < parts.length) { const pre = document.createElement("pre"); const code = document.createElement("code"); if (parts[i + 1]) code.className = "language-" + parts[i + 1]; code.textContent = parts[i + 2]; pre.append(code); element.append(pre); }
    }
  }
  function renderMessage(role, content) {
    const row = document.createElement("div"); row.className = "message " + role;
    const avatar = document.createElement("div"); avatar.className = "avatar"; avatar.textContent = role === "user" ? "Y" : "✦";
    const body = document.createElement("div"); body.className = "message-body";
    const text = document.createElement("div"); renderFormattedText(text, content); body.append(text); row.append(avatar, body);
    if (content !== "Mira is thinking…") {
      const actions = document.createElement("div"); actions.className = "message-actions";
      const copy = document.createElement("button"); copy.type = "button"; copy.className = "mini-button"; copy.textContent = "Copy"; copy.onclick = () => navigator.clipboard.writeText(content).then(() => toast("Message copied."), () => toast("Copy unavailable.")); actions.append(copy);
      if (role === "assistant") { const speak = document.createElement("button"); speak.type = "button"; speak.className = "mini-button mira-speak"; speak.textContent = "🔊 Listen"; speak.dataset.text = content.slice(0, 4000); actions.append(speak); const regen = document.createElement("button"); regen.type = "button"; regen.className = "mini-button"; regen.textContent = "Regenerate"; regen.onclick = () => regenerateLast(); actions.append(regen); }
      if (role === "user") { const edit = document.createElement("button"); edit.type = "button"; edit.className = "mini-button"; edit.textContent = "Edit"; edit.onclick = () => { const c = current(); editingIndex = c ? c.messages.map(m => m.role + "|" + m.content).lastIndexOf("user|" + content) : null; promptEl.value = content; promptEl.focus(); }; actions.append(edit); }
      body.append(actions);
    }
    messagesEl.append(row); $("conversation").scrollTop = $("conversation").scrollHeight; return row;
  }
  function showActive() {
    messagesEl.replaceChildren();
    const c = current(); $("welcome").hidden = !!(c && c.messages.length);
    if (c) c.messages.forEach((m) => renderMessage(m.role, m.content));
    renderConversationList();
  }
  function createConversation() {
    const c = { id: makeId(), title: "New conversation", messages: [], updatedAt: Date.now() };
    conversations.unshift(c); activeId = c.id; save(); showActive(); promptEl.value = ""; promptEl.focus();
  }
  function selectConversation(id) { if (busy || id === activeId) return; activeId = id; showActive(); }
  function load() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
      if (Array.isArray(saved)) conversations = saved.filter((c) => c && typeof c.id === "string" && Array.isArray(c.messages)).map((c) => ({
        id: c.id, title: String(c.title || "Conversation").slice(0, 60),
        updatedAt: Number(c.updatedAt) || Date.now(),
        messages: c.messages.filter((m) => ["user", "assistant"].includes(m.role) && typeof m.content === "string").slice(-100)
      }));
    } catch { conversations = []; }
    if (!conversations.length) {
      try {
        const old = JSON.parse(localStorage.getItem(LEGACY_KEY) || "[]");
        if (Array.isArray(old) && old.length) conversations.push({ id: makeId(), title: titleFor(old), messages: old, updatedAt: Date.now() });
      } catch {}
    }
    if (!conversations.length) createConversation();
    else { activeId = [...conversations].sort((a, b) => b.updatedAt - a.updatedAt)[0].id; showActive(); save(); }
  }
  function setBusy(value) { busy = value; $("sendBtn").disabled = value; $("sendBtn").textContent = value ? "…" : "↑"; $("stopBtn").hidden = !value; }
  async function sendMessage(raw) {
    const text = raw.trim(); const c = current();
    if (!text || busy || !c) return;
    $("welcome").hidden = true;
    if (editingIndex !== null) { c.messages = c.messages.slice(0, editingIndex); c.messages.push({ role: "user", content: text }); editingIndex = null; showActive(); }
    else { c.messages.push({ role: "user", content: text }); renderMessage("user", text); }
    c.title = c.title === "New conversation" ? titleFor(c.messages) : c.title;
    persistActive(); promptEl.value = ""; promptEl.style.height = "auto"; setBusy(true);
    const waiting = renderMessage("assistant", "Mira is thinking…"); waiting.querySelector(".message-body").classList.add("typing");
    try {
      activeController = new AbortController(); activeAnswer = "";
      const response = await fetch("/api/chat/stream", { method: "POST", headers: { "Content-Type": "application/json" }, signal: activeController.signal,
        body: JSON.stringify({ messages: c.messages.slice(-30), language: $("language").value, model: $("modelSelect").value, mode: $("assistantMode").value, web_search: $("webSearchToggle").checked }) });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Mira could not get a response.");
      }
      if (!response.body) throw new Error("This browser does not support streamed responses.");
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "", answer = "", finished = false;
      const output = waiting.querySelector(".message-body > div");
      const processEvent = (raw) => {
        const lines = raw.split("\n");
        const dataLine = lines.find((line) => line.startsWith("data:"));
        if (!dataLine) return;
        const payload = JSON.parse(dataLine.slice(5).trim() || "{}");
        if (lines.some((line) => line === "event: error")) throw new Error(payload.detail || "Streaming response failed.");
        if (payload.token) { answer += payload.token; activeAnswer = answer; output.textContent = answer; waiting.querySelector(".message-body").classList.remove("typing"); }
        if (lines.some((line) => line === "event: done")) finished = true;
      };
      while (!finished) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n"); buffer = events.pop();
        for (const event of events) processEvent(event);
      }
      if (buffer.trim()) processEvent(buffer);
      if (!answer.trim()) throw new Error("The local model returned an empty response.");
      activeAnswer = answer;
      waiting.remove(); c.messages.push({ role: "assistant", content: answer }); renderMessage("assistant", answer); persistActive(); window.dispatchEvent(new CustomEvent("mira:assistant-response", { detail: { text: answer } }));
    } catch (error) {
      if (error.name === "AbortError") {
        const partial = activeAnswer.trim(); waiting.remove();
        if (partial) { c.messages.push({ role: "assistant", content: partial }); renderMessage("assistant", partial); persistActive(); }
        toast("Generation stopped.");
      } else { waiting.remove(); const message = "Request failed: " + error.message; renderMessage("assistant", message); toast(error.message); }
    } finally { activeController = null; activeAnswer = ''; setBusy(false); promptEl.focus(); }
  }
  window.MiraVoice = { send: (text) => sendMessage(text) };
  $("sendBtn").addEventListener("click", () => sendMessage(promptEl.value));
  $("stopBtn").addEventListener("click", () => { if (activeController) activeController.abort(); });
  $("conversationSearch").addEventListener("input", renderConversationList);
  $("imageBtn").addEventListener("click", async () => { const prompt = promptEl.value.trim(); if (!prompt) { toast("Enter an image description first."); return; } $("imageBtn").disabled = true; try { const response = await fetch("/api/images/generate", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({prompt}) }); const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Image generation failed."); const img = document.createElement("img"); img.src = data.image; img.alt = prompt; img.style.maxWidth = "100%"; img.style.borderRadius = "16px"; const row = document.createElement("div"); row.className = "message assistant"; const body = document.createElement("div"); body.className = "message-body"; body.append(img); row.append(body); messagesEl.append(row); promptEl.value = ""; } catch (error) { toast(error.message); } finally { $("imageBtn").disabled = false; } });
  promptEl.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(promptEl.value); } });
  promptEl.addEventListener("input", () => { promptEl.style.height = "auto"; promptEl.style.height = Math.min(promptEl.scrollHeight, 160) + "px"; });
  $("newChat").addEventListener("click", createConversation); $("mobileNew").addEventListener("click", createConversation);
  document.querySelectorAll(".suggestion").forEach((b) => b.addEventListener("click", () => sendMessage(b.dataset.prompt)));
  async function checkStatus() {
    try {
      const r = await fetch("/api/health"); const s = await r.json(); const ready = s.configured === true;
      $("statusDot").classList.toggle("ok", ready);
      $("statusText").textContent = s.offline_ready ? "Local · " + s.model : (ready ? "Model missing · pull " + s.model : "Local model server offline");
      $("statusText").title = s.models?.length ? "Installed models: " + s.models.join(", ") : "No installed model detected";
    } catch { $("statusText").textContent = "Backend unavailable"; }
  }
  async function loadModels() { try { const response = await fetch("/api/models"); const data = await response.json(); const select = $("modelSelect"); select.replaceChildren(); const models = data.models || []; (models.length ? models : [data.default || ""]).forEach(name => { const option = document.createElement("option"); option.value = name; option.textContent = name || "Default model"; select.append(option); }); if (data.default) select.value = data.default; } catch { const option = document.createElement("option"); option.value = ""; option.textContent = "Default model"; $("modelSelect").append(option); } }
  function regenerateLast() { const c = current(); if (!c || busy) return; const index = c.messages.map(m => m.role).lastIndexOf("user"); if (index < 0) return; const prompt = c.messages[index].content; editingIndex = index; sendMessage(prompt); }
  load(); loadModels(); checkStatus();
  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
})();