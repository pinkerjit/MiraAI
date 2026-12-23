/* Mira AI Advanced enhancement layer. Works with the existing Mira starter UI. */
(() => {
  const $ = (id) => document.getElementById(id);
  const STORE = "mira-advanced-settings-v1";
  const defaults = { theme: "dark", webSearch: false, memory: "", personality: "warm", wakeWord: false };
  let settings = { ...defaults };
  try { settings = { ...defaults, ...JSON.parse(localStorage.getItem(STORE) || "{}") }; } catch {}
  let pending = [];
  const originalFetch = window.fetch.bind(window);

  function persist() { localStorage.setItem(STORE, JSON.stringify(settings)); }
  function applyTheme() {
    document.documentElement.dataset.theme = settings.theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", settings.theme === "light" ? "#f5f3fa" : "#101018");
  }
  function button(label, title, action, cls = "advanced-button") {
    const b = document.createElement("button"); b.type = "button"; b.className = cls; b.textContent = label; b.title = title; b.addEventListener("click", action); return b;
  }
  function createSettings() {
    const dialog = document.createElement("dialog"); dialog.id = "miraSettings"; dialog.className = "mira-dialog";
    dialog.innerHTML = `
      <form method="dialog" class="settings-card">
        <div class="settings-heading"><div><small>MIRA AI</small><h2>Personalize Mira</h2></div><button class="dialog-close" aria-label="Close">×</button></div>
        <label class="setting-row"><span>Appearance</span><select id="miraTheme"><option value="dark">Dark</option><option value="light">Light</option></select></label>
        <label class="setting-row"><span>Assistant personality</span><select id="miraPersonality"><option value="warm">Warm & friendly</option><option value="professional">Professional</option><option value="concise">Short & direct</option><option value="creative">Creative</option></select></label>
        <label class="setting-row"><span>Web search (Gemini Google Search)</span><input id="miraWebSearch" type="checkbox"></label>
        <label class="setting-row"><span>Wake-word experiment</span><input id="miraWake" type="checkbox"></label>
        <p class="settings-help">Wake-word listening is experimental and only works while this page is open; it is not always-on background listening.</p>
        <label class="memory-label" for="miraMemory">Mira memory notes <small>Stored on this device and sent with chat requests. Add only information you want Mira to use.</small></label>
        <textarea id="miraMemory" rows="4" maxlength="3000" placeholder="Example: I prefer concise answers. My preferred language is English."></textarea>
        <div class="settings-actions"><button value="cancel" class="secondary-action">Close</button><button id="miraSave" value="save" class="primary-action">Save settings</button></div>
      </form>`;
    document.body.append(dialog);
    dialog.addEventListener("close", () => {});
    $("miraTheme").value = settings.theme; $("miraPersonality").value = settings.personality;
    $("miraWebSearch").checked = settings.webSearch; $("miraWake").checked = settings.wakeWord; $("miraMemory").value = settings.memory;
    $("miraSave").addEventListener("click", (e) => {
      e.preventDefault();
      settings.theme = $("miraTheme").value; settings.personality = $("miraPersonality").value;
      settings.webSearch = $("miraWebSearch").checked; settings.wakeWord = $("miraWake").checked;
      settings.memory = $("miraMemory").value.trim(); persist(); applyTheme(); dialog.close();
      toast("Mira settings saved on this device.");
      setupWakeWord();
    });
    return dialog;
  }
  let dialog;
  function toast(message) {
    let el = $("miraToast");
    if (!el) { el = document.createElement("div"); el.id = "miraToast"; el.className = "mira-toast"; document.body.append(el); }
    el.textContent = message; el.classList.add("visible"); clearTimeout(el._timer); el._timer = setTimeout(() => el.classList.remove("visible"), 2600);
  }
  function exportChat() {
    const chat = JSON.parse(localStorage.getItem("mira-ai-chat-v2") || "[]");
    const blob = new Blob([JSON.stringify({ app: "Mira AI", exportedAt: new Date().toISOString(), messages: chat }, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob); const a = document.createElement("a"); a.href = url; a.download = "mira-chat-history.json"; a.click(); URL.revokeObjectURL(url);
  }
  function addAttachmentUI() {
    const left = document.querySelector(".composer-left");
    const input = document.createElement("input"); input.type = "file"; input.id = "miraFiles"; input.accept = "image/jpeg,image/png,image/webp,application/pdf,text/plain"; input.multiple = true; input.hidden = true;
    document.body.append(input);
    const attach = button("＋", "Attach images, PDF or text files", () => input.click());
    attach.classList.add("attach-button"); left.prepend(attach);
    const preview = document.createElement("div"); preview.id = "miraAttachmentPreview"; preview.className = "attachment-preview";
    document.querySelector(".composer").prepend(preview);
    input.addEventListener("change", async () => {
      const chosen = [...input.files];
      if (pending.length + chosen.length > 4) { toast("Attach up to 4 files per message."); input.value = ""; return; }
      for (const file of chosen) {
        if (file.size > 8 * 1024 * 1024) { toast(file.name + " is larger than 8 MB."); continue; }
        if (!["image/jpeg","image/png","image/webp","application/pdf","text/plain"].includes(file.type)) { toast("Unsupported file: " + file.name); continue; }
        const dataUrl = await new Promise((resolve, reject) => { const r = new FileReader(); r.onload = () => resolve(r.result); r.onerror = reject; r.readAsDataURL(file); });
        pending.push({ name: file.name, mime_type: file.type, data: String(dataUrl).split(",")[1] });
      }
      renderPending(); input.value = "";
    });
  }
  function renderPending() {
    const box = $("miraAttachmentPreview"); box.innerHTML = "";
    pending.forEach((file, i) => {
      const chip = document.createElement("span"); chip.className = "attachment-chip"; chip.textContent = "📎 " + file.name;
      const remove = button("×", "Remove attachment", () => { pending.splice(i, 1); renderPending(); }, "remove-attachment");
      chip.append(remove); box.append(chip);
    });
    box.hidden = !pending.length;
  }
  window.fetch = async (input, init = {}) => {
    if (String(input).includes("/api/chat") && init.body) {
      try {
        const body = JSON.parse(init.body);
        body.web_search = settings.webSearch;
        body.memory = settings.memory;
        body.personality = settings.personality;
        if (pending.length) body.attachments = pending.map(({name,mime_type,data}) => ({name,mime_type,data}));
        init = { ...init, body: JSON.stringify(body) };
        const hadPending = pending.length > 0;
        const result = await originalFetch(input, init);
        if (hadPending) { pending = []; renderPending(); }
        return result;
      } catch (e) { if (e instanceof SyntaxError) return originalFetch(input, init); throw e; }
    }
    return originalFetch(input, init);
  };
  function setupWakeWord() {
    if (!settings.wakeWord) return;
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { toast("Wake-word detection is not supported in this browser."); return; }
    if (window.__miraWakeRecognition) return;
    const rec = new SR(); rec.continuous = true; rec.interimResults = true; rec.lang = $("language")?.value || "en-US";
    rec.onresult = (event) => {
      const transcript = Array.from(event.results).map(r => r[0].transcript).join(" ").toLowerCase();
      if (transcript.includes("hey mira")) {
        rec.stop(); toast("Mira heard you. You can speak now.");
        $("micBtn")?.click();
      }
    };
    rec.onerror = () => { window.__miraWakeRecognition = null; };
    rec.onend = () => { window.__miraWakeRecognition = null; };
    try { rec.start(); window.__miraWakeRecognition = rec; } catch {}
  }
  function addToolbar() {
    const controls = document.querySelector(".topbar-controls");
    controls.append(
      button("☼", "Switch appearance", () => { settings.theme = settings.theme === "dark" ? "light" : "dark"; persist(); applyTheme(); }),
      button("⚙", "Mira settings", () => { dialog.showModal(); }, "advanced-button settings-button"),
      button("⇩", "Export conversation history", exportChat)
    );
    const search = document.createElement("label"); search.className = "search-toggle"; search.title = "Enable Google Search grounding for answers";
    const check = document.createElement("input"); check.type = "checkbox"; check.checked = settings.webSearch;
    check.addEventListener("change", () => { settings.webSearch = check.checked; persist(); toast(check.checked ? "Web search enabled for new messages." : "Web search disabled."); });
    search.append(check, document.createTextNode("Search")); controls.append(search);
  }
  function personalityInstruction() {
    const old = window.fetch;
    // Personality is appended to local memory without changing the user's saved note.
    const style = { warm: "Use a warm, friendly tone.", professional: "Use a professional tone.", concise: "Be concise and direct.", creative: "Be imaginative while staying accurate." }[settings.personality];
    if (style && !settings.memory.includes(style)) settings.memory = [settings.memory, style].filter(Boolean).join("\n");
  }
  function init() {
    applyTheme(); dialog = createSettings(); addToolbar(); addAttachmentUI(); setupWakeWord(); personalityInstruction();
    const clear = button("Clear local chat", "Delete chat history stored in this browser", () => {
      if (confirm("Delete the conversation history saved on this device?")) { localStorage.removeItem("mira-ai-chat-v2"); location.reload(); }
    }, "secondary-action clear-chat"); document.querySelector(".sidebar-bottom")?.prepend(clear);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();