const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// ====================================================================
// Content: examples, scam library, quiz
// ====================================================================
const EXAMPLES = {
  bank: "Dear Customer, your SBI account will be BLOCKED today due to pending KYC. Update immediately: http://sbi-kyc-update.xyz/verify and share the OTP sent to your mobile to avoid suspension.",
  arrest: "This is officer Sharma from CBI Mumbai. A parcel in your name contains illegal drugs. You are under digital arrest. Do not tell your family. Transfer Rs 95,000 for verification or police will reach your home in 2 hours.",
  job: "Congratulations! You are selected for a part-time job. Like YouTube videos and earn Rs 3000 daily. Contact HR on Telegram @easyjobs_hr. Small registration fee of Rs 499 required.",
  family: "Hi Mum, this is my new number, my phone broke. I need to pay a bill urgently, can you send money to this account? I'll pay you back tomorrow ❤️",
  safe: "Hi! Just a reminder that our team meeting moved to 3pm tomorrow in room B. See you there.",
  delivery: "India Post: Your package could not be delivered due to incomplete address. Update within 12 hours or it will be returned: https://indiapost-redelivery.top/in",
  lottery: "CONGRATULATIONS!!! Your mobile number has won Rs 25,00,000 in the KBC Lucky Draw 2026. To claim, pay the processing tax of Rs 12,500 and WhatsApp Mr. Rana Singh on +91 9xxxx xxxxx.",
  investment: "Join our VIP stock tips group 📈 Our members made 300% returns this month. Download the TradePro app from this link and start with just Rs 10,000. Limited seats!",
  electricity: "Dear consumer, your electricity power will be disconnected tonight at 9:30 PM because your previous month bill was not updated. Please immediately contact our electricity officer 9xxxxxxxxx.",
};

const LIBRARY = [
  { emoji: "👮", name: "Digital arrest", how: "A fake police, CBI or customs officer says a parcel or account in your name is linked to a crime, keeps you on a video call and demands money to 'clear' you.",
    signs: ["Threat of arrest by phone or video", "'Don't tell anyone'", "Payment for 'verification'"], ex: "arrest" },
  { emoji: "🏦", name: "Fake KYC / account blocked", how: "A message says your bank, UPI or wallet account will be blocked unless you update KYC through a link or share an OTP.",
    signs: ["Urgent deadline", "Look-alike link", "Asks for OTP or PIN"], ex: "bank" },
  { emoji: "💼", name: "Task / job scam", how: "Easy online tasks (likes, reviews) pay a little at first to win trust, then you must 'deposit' to unlock bigger earnings — and lose it all.",
    signs: ["Too-good-to-be-true pay", "Telegram/WhatsApp 'HR'", "Pay to work"], ex: "job" },
  { emoji: "👪", name: "\"Hi Mum, new number\"", how: "Someone pretends to be your child or relative on a new number and urgently needs money.",
    signs: ["Unknown number", "Emotional urgency", "Pay to a stranger's account"], ex: "family" },
  { emoji: "📦", name: "Fake delivery", how: "A courier or postal message says your parcel is stuck and asks you to update your address or pay a small fee through a link.",
    signs: ["Parcel you didn't expect", "Tiny fee", "Strange website ending"], ex: "delivery" },
  { emoji: "🎰", name: "Lottery & prize", how: "You 'won' a draw you never entered and must pay a tax or fee to receive the prize.",
    signs: ["Prize you never entered", "Fee before payout", "Personal WhatsApp contact"], ex: "lottery" },
  { emoji: "📈", name: "Investment & crypto", how: "A group promises huge guaranteed returns and pushes you to install an unknown trading app or send crypto.",
    signs: ["Guaranteed high returns", "Unknown app link", "Pressure: limited seats"], ex: "investment" },
  { emoji: "⚡", name: "Utility disconnection", how: "A fake electricity or gas office says your power will be cut tonight unless you call an 'officer' — who then asks you to install an app or pay.",
    signs: ["Cut-off tonight", "Personal mobile number", "Asks to install an app"], ex: "electricity" },
];

const QUIZ = [
  { from: "SMS · VM-HDFCBK", text: "Your OTP for login is 482910. Do not share this OTP with anyone, including bank staff. — HDFC Bank", scam: false,
    why: "This is a normal OTP message: it doesn't ask you to do anything and it warns you not to share the code. (It becomes a scam the moment someone calls you asking for it!)" },
  { from: "WhatsApp · +91 7xxxx xxxxx", text: "Hello sir, I am from Amazon HR. Part-time job, earn Rs 3000/day by liking hotel reviews. Interested?", scam: true,
    why: "Classic task scam: unsolicited job, unrealistic pay for trivial work, recruiter on WhatsApp. Real companies don't hire like this." },
  { from: "SMS · +91 9xxxx xxxxx", text: "Dear customer, your electricity will be disconnected tonight at 9:30 PM. Call our officer immediately on 9xxxxxxxxx.", scam: true,
    why: "Utility companies don't send threats from personal mobile numbers. The 'officer' will ask you to install a remote-access app or pay." },
  { from: "Email · Google", text: "New sign-in to your Google Account on a Windows device. If this was you, you don't need to do anything. If not, we'll help you secure your account.", scam: false,
    why: "A genuine security alert: no threat, no link you must click, and 'you don't need to do anything'. Still, check via your account settings rather than links." },
  { from: "Phone call (transcript)", text: "This is customs. A parcel with illegal items is registered on your Aadhaar. Stay on this video call. Don't tell your family. Pay the security deposit to avoid arrest.", scam: true,
    why: "'Digital arrest' scam: no agency arrests people by video call or asks for payment. Isolation ('don't tell your family') is a huge red flag." },
  { from: "WhatsApp · Mum", text: "Beta, did you reach home safely? Call me when you are free. Papa is asking about Sunday lunch.", scam: false,
    why: "A normal family message: known contact, no money, no link, no urgency." },
];

const LEVEL = {
  safe: { icon: "✅", title: "Looks safe", color: "var(--safe)" },
  suspicious: { icon: "⚠️", title: "Be careful", color: "var(--warn)" },
  dangerous: { icon: "🚫", title: "Likely a scam", color: "var(--danger)" },
};

// ====================================================================
// Small helpers
// ====================================================================
function store(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch { return null; }
}

function useExample(key) {
  $('.tab[data-tab="text"]').click();
  $("#text").value = EXAMPLES[key] || "";
  $("#check").scrollIntoView({ behavior: "smooth" });
  setTimeout(() => $("#text").focus({ preventScroll: true }), 400);
}

function helpHtml(helplines) {
  return (helplines?.items || [])
    .map((h) =>
      h.href
        ? `<div>${esc(h.label)}: <a href="${esc(h.href)}" target="_blank" rel="noopener">${esc(h.value)}</a></div>`
        : `<div>${esc(h.label)} — ${esc(h.value)}</div>`
    )
    .join("");
}

// ====================================================================
// Checker inputs
// ====================================================================
let activeTab = "text";
let imageFile = null;
let audioBlob = null;

const tabs = [...$$(".tab")];
function selectTab(btn, focus = false) {
  activeTab = btn.dataset.tab;
  tabs.forEach((b) => {
    const on = b === btn;
    b.classList.toggle("active", on);
    b.setAttribute("aria-selected", String(on));
    b.tabIndex = on ? 0 : -1; // roving tabindex (WAI-ARIA tabs pattern)
  });
  $$(".panel").forEach((p) => p.classList.toggle("hidden", p.dataset.panel !== activeTab));
  if (focus) btn.focus();
}
tabs.forEach((btn, i) => {
  btn.addEventListener("click", () => selectTab(btn));
  btn.addEventListener("keydown", (e) => {
    const moves = { ArrowRight: 1, ArrowLeft: -1, Home: -i, End: tabs.length - 1 - i };
    if (!(e.key in moves)) return;
    e.preventDefault();
    selectTab(tabs[(i + moves[e.key] + tabs.length) % tabs.length], true);
  });
});

$$("[data-example]").forEach((c) => c.addEventListener("click", () => useExample(c.dataset.example)));

fetch("/api/countries")
  .then((r) => r.json())
  .then((list) => {
    const sel = $("#country");
    list.forEach((c) => sel.add(new Option(c.name, c.code)));
    sel.value = store("country") || "IN";
  });
$("#language").value = store("language") || "English";
$("#language").addEventListener("change", (e) => store("language", e.target.value));
$("#country").addEventListener("change", (e) => store("country", e.target.value));

function setImage(file) {
  if (!file || !file.type.startsWith("image/")) return;
  imageFile = file;
  const img = $("#preview");
  img.src = URL.createObjectURL(file);
  img.classList.remove("hidden");
  $("#drop-label").textContent = "✔ " + (file.name || "screenshot") + " — tap to change";
}
$("#image").addEventListener("change", (e) => setImage(e.target.files[0]));
const drop = $("#drop");
drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
drop.addEventListener("dragleave", () => drop.classList.remove("over"));
drop.addEventListener("drop", (e) => {
  e.preventDefault(); drop.classList.remove("over");
  setImage(e.dataTransfer.files[0]);
});
document.addEventListener("paste", (e) => {
  const item = [...(e.clipboardData?.items || [])].find((i) => i.type.startsWith("image/"));
  if (item) {
    setImage(item.getAsFile());
    $('.tab[data-tab="image"]').click();
  }
});

let recorder = null;
let stopTimer = null;
$("#rec-btn").addEventListener("click", async () => {
  if (recorder && recorder.state === "recording") return recorder.stop();
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = () => {
      clearTimeout(stopTimer);
      stream.getTracks().forEach((t) => t.stop());
      audioBlob = new Blob(chunks, { type: recorder.mimeType.split(";")[0] || "audio/webm" });
      const player = $("#rec-player");
      player.src = URL.createObjectURL(audioBlob);
      player.classList.remove("hidden");
      $("#rec-btn").classList.remove("recording");
      $("#rec-btn").textContent = "●";
      $("#rec-btn").setAttribute("aria-pressed", "false");
      $("#rec-btn").setAttribute("aria-label", "Start recording");
      $("#rec-status").textContent = "Recorded. Tap ● to record again.";
    };
    recorder.start();
    stopTimer = setTimeout(() => recorder.state === "recording" && recorder.stop(), 60000);
    $("#rec-btn").classList.add("recording");
    $("#rec-btn").textContent = "■";
    $("#rec-btn").setAttribute("aria-pressed", "true");
    $("#rec-btn").setAttribute("aria-label", "Stop recording");
    $("#rec-status").textContent = "Recording… tap ■ to stop";
  } catch {
    $("#rec-status").textContent = "Microphone not available. Allow access or use the Text tab.";
  }
});
$("#audio-file").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (!file) return;
  audioBlob = file;
  const player = $("#rec-player");
  player.src = URL.createObjectURL(file);
  player.classList.remove("hidden");
  $("#rec-status").textContent = "✔ " + file.name;
});

// Message shared from WhatsApp/SMS (installed app) arrives as /?text=...
(() => {
  const p = new URLSearchParams(location.search);
  const shared = [p.get("title"), p.get("text"), p.get("url")].filter(Boolean).join("\n").trim();
  if (shared) {
    $("#text").value = shared.slice(0, 8000);
    history.replaceState(null, "", "/#check");
    setTimeout(() => $("#check").scrollIntoView(), 50);
  }
})();

// ====================================================================
// Read aloud
// ====================================================================
const LANG_CODES = {
  English: "en-IN", Hindi: "hi-IN", Bengali: "bn-IN", Tamil: "ta-IN", Telugu: "te-IN", Marathi: "mr-IN",
  Gujarati: "gu-IN", Kannada: "kn-IN", Malayalam: "ml-IN", Punjabi: "pa-IN", Urdu: "ur-PK", French: "fr-FR",
  Spanish: "es-ES", Portuguese: "pt-BR", Arabic: "ar-SA", Swahili: "sw-KE", Yoruba: "yo-NG", Hausa: "ha-NG",
  Indonesian: "id-ID", Chinese: "zh-CN",
};
const synth = window.speechSynthesis;
if (synth) synth.getVoices();

function speak(text, language, btn) {
  const label = btn.dataset.label || btn.textContent;
  btn.dataset.label = label;
  if (!synth) { btn.textContent = "🔇 Not supported"; return; }
  if (synth.speaking) { synth.cancel(); btn.textContent = label; return; }
  const code = LANG_CODES[language] || "en-IN";
  const base = code.split("-")[0];
  const voices = synth.getVoices();
  const voice = voices.find((v) => v.lang === code) || voices.find((v) => v.lang.toLowerCase().startsWith(base));
  const u = new SpeechSynthesisUtterance(text);
  u.lang = code;
  if (voice) u.voice = voice;
  u.rate = 0.9;
  u.onend = u.onerror = () => { btn.textContent = label; };
  btn.textContent = "⏹";
  synth.speak(u);
  if (!voice && voices.length) {
    setTimeout(() => { if (!synth.speaking) btn.textContent = `🔇 No ${language} voice on this device`; }, 1200);
  }
}

// ====================================================================
// Analyse
// ====================================================================
let current = null; // context for the chat assistant
let chatHistory = [];

$("#analyze").addEventListener("click", async () => {
  const form = new FormData();
  const language = $("#language").value;
  form.append("language", language);
  form.append("country", $("#country").value || "OTHER");
  let preview = "";
  if (activeTab === "text") { form.append("text", $("#text").value); preview = $("#text").value; }
  if (activeTab === "image" && imageFile) { form.append("image", imageFile); preview = "🖼️ Screenshot"; }
  if (activeTab === "audio" && audioBlob) {
    const ext = audioBlob.type.includes("mp4") ? "m4a" : audioBlob.type.includes("ogg") ? "ogg" : audioBlob.type.includes("wav") ? "wav" : audioBlob.type.includes("mpeg") ? "mp3" : "webm";
    form.append("audio", audioBlob, audioBlob.name || "voice." + ext);
    preview = "🎙️ Voice recording";
  }

  const btn = $("#analyze");
  btn.disabled = true;
  btn.textContent = "Analysing…";
  const out = $("#result");
  out.innerHTML = `<div class="loading"><div class="spinner"></div><div>Gemini is reading the message, checking scam patterns and preparing your answer…</div></div>`;
  out.classList.remove("hidden");
  synth?.cancel();
  try {
    const res = await fetch("/api/analyze", { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Something went wrong");
    render(data, language, activeTab === "text" ? $("#text").value : data.transcript || "");
    addHistory(data, language, preview);
  } catch (err) {
    out.innerHTML = `<p class="error">⚠️ ${esc(err.message)}</p>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "🔍 Check this message";
  }
});

function render(d, language = "English", content = "") {
  const L = LEVEL[d.risk_level] || LEVEL.suspicious;
  const flags = (d.red_flags || [])
    .map((f) => `<li dir="auto"><strong>${esc(f.signal)}</strong><span>${esc(f.explanation)}</span></li>`).join("");
  const actions = (d.actions || []).map((a) => `<li dir="auto">${esc(a)}</li>`).join("");
  const help = helpHtml(d.helplines);
  current = { ...d, content: (content || "").slice(0, 3000), language };
  chatHistory = [];

  const suggestions = d.risk_level === "safe"
    ? ["How can I be sure it's real?", "What scams should I watch out for?", "Explain it more simply"]
    : ["I already clicked the link, what now?", "How can I check if it's real?", "Should I report it?", "Explain it more simply"];

  const out = $("#result");
  out.innerHTML = `
    <div class="verdict ${esc(d.risk_level)}">
      <div class="icon" aria-hidden="true">${L.icon}</div>
      <div>
        <h2>${L.title} · ${d.risk_score}/100</h2>
        <div class="type">${esc(d.scam_type)}</div>
      </div>
    </div>
    <div class="meter" role="img" aria-label="Risk score ${d.risk_score} out of 100"><div style="width:${d.risk_score}%;background:${L.color}"></div></div>
    <p class="summary" dir="auto">${esc(d.summary)}</p>
    ${flags ? `<h3>🚩 Warning signs</h3><ul class="flags">${flags}</ul>` : ""}
    ${actions ? `<h3>👉 What to do now</h3><ol class="actions">${actions}</ol>` : ""}
    ${help ? `<h3>📞 Report it (${esc(d.helplines.name)})</h3><div class="help">${help}</div>` : ""}
    ${d.transcript ? `<h3>📝 What we read / heard</h3><div class="transcript" dir="auto">${esc(d.transcript)}</div>` : ""}
    <div class="row">
      <button type="button" class="secondary" id="listen" aria-label="Listen to the answer">🔊 Listen</button>
      <button type="button" class="secondary" id="share">📤 Warn family</button>
      <button type="button" class="secondary" id="again">↺ New check</button>
    </div>
    ${d.risk_level !== "safe" ? `<button type="button" class="danger-btn" id="emergency2">🚨 I already paid or shared my details</button>` : ""}
    <div class="chat">
      <h3>💬 Ask ScamShield about this message</h3>
      <div class="suggest" role="group" aria-label="Suggested questions">${suggestions.map((s) => `<button type="button" class="chip ask">${esc(s)}</button>`).join("")}</div>
      <div class="chat-log" id="chat-log" role="log" aria-live="polite" aria-label="Conversation with the assistant"></div>
      <form class="chat-form" id="chat-form">
        <label for="chat-input" class="sr-only">Your question</label>
        <input id="chat-input" maxlength="500" placeholder="Ask a question in any language…" autocomplete="off" dir="auto" />
        <button class="btn btn-primary btn-sm" type="submit">Send</button>
      </form>
    </div>
    <div class="mode">${d.mode === "gemini" ? "Analysed by Google Gemini" : "Offline checker (rule-based)"}${d.notice ? " · " + esc(d.notice) : ""}</div>
  `;
  out.classList.remove("hidden");
  out.scrollIntoView({ behavior: "smooth", block: "start" });
  out.focus({ preventScroll: true }); // screen readers land on the verdict

  const spoken = [`${L.title}. ${d.summary}`, ...(d.red_flags || []).map((f) => f.explanation), ...(d.actions || [])].join(" ");
  $("#listen").onclick = (e) => speak(spoken, language, e.currentTarget);
  if ($("#emergency2")) $("#emergency2").onclick = () => { synth?.cancel(); showEmergency(); };
  $("#again").onclick = () => {
    synth?.cancel();
    out.classList.add("hidden");
    $("#text").value = "";
    $("#check").scrollIntoView({ behavior: "smooth" });
  };
  $("#share").onclick = async () => {
    const msg = `${L.icon} ScamShield: ${L.title} (${d.risk_score}/100) — ${d.scam_type}\n${d.summary}\n\nCheck suspicious messages: ${location.origin}`;
    try {
      if (navigator.share) await navigator.share({ text: msg });
      else { await navigator.clipboard.writeText(msg); $("#share").textContent = "✔ Copied"; }
    } catch { /* cancelled */ }
  };
  $$(".ask").forEach((b) => (b.onclick = () => ask(b.textContent)));
  $("#chat-form").onsubmit = (e) => {
    e.preventDefault();
    const q = $("#chat-input").value.trim();
    if (q) ask(q);
  };
}

// ====================================================================
// Chat assistant (follow-up questions)
// ====================================================================
function bubble(role, text) {
  const div = document.createElement("div");
  div.className = `bubble ${role}`;
  div.dir = "auto";
  div.textContent = text;
  if (role === "assistant" && text && !text.startsWith("…")) {
    const b = document.createElement("button");
    b.className = "say";
    b.type = "button";
    b.title = "Listen";
    b.setAttribute("aria-label", "Listen to this answer");
    b.textContent = "🔊";
    b.onclick = () => speak(text, current?.language || "English", b);
    div.appendChild(b);
  }
  $("#chat-log").appendChild(div);
  div.scrollIntoView({ behavior: "smooth", block: "nearest" });
  return div;
}

async function ask(question) {
  if (!current) return;
  $("#chat-input").value = "";
  bubble("user", question);
  const pending = bubble("assistant", "… thinking");
  try {
    const res = await fetch("/api/followup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        context: { risk_level: current.risk_level, risk_score: current.risk_score, scam_type: current.scam_type,
                   summary: current.summary, red_flags: current.red_flags, content: current.content },
        history: chatHistory.slice(-6),
        language: $("#language").value,
        country: $("#country").value || "OTHER",
      }),
    });
    const data = await res.json();
    const answer = res.ok ? data.answer : (data.detail?.[0]?.msg || data.detail || "Something went wrong");
    pending.remove();
    bubble("assistant", String(answer));
    chatHistory.push({ role: "user", text: question }, { role: "assistant", text: String(answer) });
  } catch {
    pending.remove();
    bubble("assistant", "Connection problem. Please try again.");
  }
}

// ====================================================================
// Emergency mode
// ====================================================================
async function showEmergency() {
  const language = $("#language").value;
  const country = $("#country").value || "OTHER";
  const out = $("#result");
  out.innerHTML = `<div class="loading"><div class="spinner"></div><div>Loading emergency steps…</div></div>`;
  out.classList.remove("hidden");
  out.scrollIntoView({ behavior: "smooth", block: "start" });
  try {
    const r = await fetch(`/api/emergency?language=${encodeURIComponent(language)}&country=${encodeURIComponent(country)}`);
    const d = await r.json();
    const steps = d.steps.map((s, i) => `<li dir="auto"><strong>${i + 1}. ${esc(s.title)}</strong><span>${esc(s.text)}</span></li>`).join("");
    out.innerHTML = `
      <div class="verdict dangerous"><div class="icon" aria-hidden="true">🚨</div><div><h2>Act now — step by step</h2>
        <div class="type">You are not alone, and it is not your fault. Follow these steps in order.</div></div></div>
      <h3>📞 Call first (${esc(d.helplines.name)})</h3><div class="help">${helpHtml(d.helplines)}</div>
      <h3>✅ What to do</h3><ol class="flags steps">${steps}</ol>
      <div class="row">
        <button type="button" class="secondary" id="listen" aria-label="Listen to the steps">🔊 Listen</button>
        <button type="button" class="secondary" id="again">↺ Back</button>
      </div>`;
    out.focus({ preventScroll: true });
    const spoken = d.steps.map((s, i) => `${i + 1}. ${s.title}. ${s.text}`).join(" ");
    $("#listen").onclick = (e) => speak(spoken, d.translated ? language : "English", e.currentTarget);
    $("#again").onclick = () => { synth?.cancel(); out.classList.add("hidden"); $("#check").scrollIntoView({ behavior: "smooth" }); };
  } catch {
    out.innerHTML = `<p class="error">⚠️ Could not load the steps. Call your bank and your national cybercrime helpline now.</p>`;
  }
}
$("#emergency").addEventListener("click", () => { $("#check").scrollIntoView({ behavior: "smooth" }); showEmergency(); });

// ====================================================================
// Recent checks (stored only on this device)
// ====================================================================
const HKEY = "scamshield_history";
function loadHistory() {
  try { return JSON.parse(store(HKEY) || "[]"); } catch { return []; }
}
function addHistory(d, language, preview) {
  const list = loadHistory();
  list.unshift({ t: Date.now(), language, preview: (preview || d.scam_type || "").slice(0, 80), d });
  store(HKEY, JSON.stringify(list.slice(0, 8)));
  renderHistory();
}
function renderHistory() {
  const list = loadHistory();
  const ul = $("#history");
  if (!list.length) {
    ul.innerHTML = `<li class="muted small">Your checks will appear here (saved only on this device).</li>`;
    return;
  }
  ul.innerHTML = "";
  list.forEach((h) => {
    const L = LEVEL[h.d.risk_level] || LEVEL.suspicious;
    const li = document.createElement("li");
    const ago = Math.max(1, Math.round((Date.now() - h.t) / 60000));
    li.innerHTML = `<button type="button"><span class="dot" aria-hidden="true" style="background:${L.color}"></span>
      <span style="min-width:0"><div class="h-text">${esc(h.preview)}</div>
      <div class="h-meta">${L.title} · ${h.d.risk_score}/100 · ${ago < 60 ? ago + " min" : Math.round(ago / 60) + " h"} ago</div></span></button>`;
    li.querySelector("button").onclick = () => render(h.d, h.language, h.preview);
    ul.appendChild(li);
  });
}
$("#clear-history").addEventListener("click", () => { store(HKEY, "[]"); renderHistory(); });
renderHistory();

// ====================================================================
// Scam library
// ====================================================================
$("#library-grid").innerHTML = LIBRARY.map((s) => `
  <article class="scam-card">
    <span class="emoji" aria-hidden="true">${s.emoji}</span>
    <h3>${esc(s.name)}</h3>
    <p>${esc(s.how)}</p>
    <ul>${s.signs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
    <button type="button" class="chip" data-lib="${s.ex}" aria-label="Test an example of ${esc(s.name)}">🔍 Test an example</button>
  </article>`).join("");
$$("[data-lib]").forEach((b) => b.addEventListener("click", () => useExample(b.dataset.lib)));

// ====================================================================
// Quiz
// ====================================================================
let qi = 0;
let qscore = 0;
function renderQuiz() {
  const card = $("#quiz-card");
  if (qi >= QUIZ.length) {
    const msg = qscore === QUIZ.length ? "Perfect! You have a sharp eye. 🏆" : qscore >= 4 ? "Great job! Stay alert. 👏" : "Scammers are tricky — keep ScamShield close. 💪";
    card.innerHTML = `<div class="quiz-end"><div class="big">${qscore}/${QUIZ.length}</div><p>${msg}</p>
      <div class="row"><button type="button" class="secondary" id="q-restart">↺ Play again</button>
      <button type="button" class="secondary" id="q-share">📤 Challenge a friend</button></div></div>`;
    $("#q-restart").onclick = () => { qi = 0; qscore = 0; renderQuiz(); };
    $("#q-share").onclick = async () => {
      const t = `I scored ${qscore}/${QUIZ.length} on the ScamShield "Scam or not?" quiz. Can you beat me? ${location.origin}/#quiz`;
      try { if (navigator.share) await navigator.share({ text: t }); else { await navigator.clipboard.writeText(t); $("#q-share").textContent = "✔ Copied"; } } catch {}
    };
    return;
  }
  const q = QUIZ[qi];
  card.innerHTML = `
    <div class="quiz-top"><span>Question ${qi + 1} of ${QUIZ.length}</span><span>Score: ${qscore}</span></div>
    <div class="quiz-progress"><div style="width:${(qi / QUIZ.length) * 100}%"></div></div>
    <div class="quiz-msg" role="article" aria-label="Message ${qi + 1}"><div class="quiz-from">${esc(q.from)}</div>${esc(q.text)}</div>
    <div class="quiz-choices">
      <button type="button" class="btn btn-ghost" data-a="1">🚫 Scam</button>
      <button type="button" class="btn btn-ghost" data-a="0">✅ Safe</button>
    </div>
    <div id="q-fb"></div>`;
  card.querySelectorAll("[data-a]").forEach((b) =>
    b.addEventListener("click", () => {
      const right = (b.dataset.a === "1") === q.scam;
      if (right) qscore++;
      card.querySelectorAll("[data-a]").forEach((x) => (x.disabled = true));
      $("#q-fb").innerHTML = `<div class="quiz-feedback ${right ? "right" : "wrong"}">
        <b>${right ? "✔ Correct!" : "✘ Not quite."}</b> This message is <b>${q.scam ? "a scam" : "safe"}</b>.<br>${esc(q.why)}</div>
        <div class="row"><button type="button" class="btn btn-primary btn-block" id="q-next">${qi + 1 < QUIZ.length ? "Next →" : "See my score"}</button></div>`;
      $("#q-next").focus();
      $("#q-next").onclick = () => { qi++; renderQuiz(); };
    })
  );
}
renderQuiz();

// ====================================================================
// Installable app (PWA)
// ====================================================================
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
let installPrompt = null;
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  installPrompt = e;
  $("#install").classList.remove("hidden");
});
$("#install").addEventListener("click", async () => {
  if (!installPrompt) return;
  installPrompt.prompt();
  await installPrompt.userChoice;
  installPrompt = null;
  $("#install").classList.add("hidden");
});
