const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

const EXAMPLES = {
  bank: "Dear Customer, your SBI account will be BLOCKED today due to pending KYC. Update immediately: http://sbi-kyc-update.xyz/verify and share the OTP sent to your mobile to avoid suspension.",
  arrest: "This is officer Sharma from CBI Mumbai. A parcel in your name contains illegal drugs. You are under digital arrest. Do not tell your family. Transfer Rs 95,000 for verification or police will reach your home in 2 hours.",
  job: "Congratulations! You are selected for a part-time job. Like YouTube videos and earn Rs 3000 daily. Contact HR on Telegram @easyjobs_hr. Small registration fee of Rs 499 required.",
  family: "Hi Mum, this is my new number, my phone broke. I need to pay a bill urgently, can you send money to this account? I'll pay you back tomorrow ❤️",
  safe: "Hi! Just a reminder that our team meeting moved to 3pm tomorrow in room B. See you there.",
};

const LEVEL = {
  safe: { icon: "✅", title: "Looks safe", color: "var(--safe)" },
  suspicious: { icon: "⚠️", title: "Be careful", color: "var(--warn)" },
  dangerous: { icon: "🚫", title: "Likely a scam", color: "var(--danger)" },
};

let activeTab = "text";
let imageFile = null;
let audioBlob = null;

// ---------- tabs ----------
$$(".tab").forEach((btn) =>
  btn.addEventListener("click", () => {
    activeTab = btn.dataset.tab;
    $$(".tab").forEach((b) => {
      b.classList.toggle("active", b === btn);
      b.setAttribute("aria-selected", b === btn);
    });
    $$(".panel").forEach((p) => p.classList.toggle("hidden", p.dataset.panel !== activeTab));
  })
);

$$(".chip").forEach((c) =>
  c.addEventListener("click", () => {
    $("#text").value = EXAMPLES[c.dataset.example];
    $("#text").focus();
  })
);

// ---------- countries & remembered prefs ----------
function pref(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch { return null; }
}

fetch("/api/countries")
  .then((r) => r.json())
  .then((list) => {
    const sel = $("#country");
    list.forEach((c) => sel.add(new Option(c.name, c.code)));
    sel.value = pref("country") || "IN";
  });
$("#language").value = pref("language") || "English";
$("#language").addEventListener("change", (e) => pref("language", e.target.value));
$("#country").addEventListener("change", (e) => pref("country", e.target.value));

// ---------- screenshot ----------
function setImage(file) {
  if (!file || !file.type.startsWith("image/")) return;
  imageFile = file;
  const img = $("#preview");
  img.src = URL.createObjectURL(file);
  img.classList.remove("hidden");
  $("#drop-label").textContent = "✔ " + file.name + " — tap to change";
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

// ---------- voice ----------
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
      $("#rec-status").textContent = "Recorded. Tap ● to record again.";
    };
    recorder.start();
    stopTimer = setTimeout(() => recorder.state === "recording" && recorder.stop(), 60000);
    $("#rec-btn").classList.add("recording");
    $("#rec-btn").textContent = "■";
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

// ---------- analyse ----------
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

$("#analyze").addEventListener("click", async () => {
  const form = new FormData();
  form.append("language", $("#language").value);
  form.append("country", $("#country").value || "OTHER");
  if (activeTab === "text") form.append("text", $("#text").value);
  if (activeTab === "image" && imageFile) form.append("image", imageFile);
  if (activeTab === "audio" && audioBlob) {
    const ext = audioBlob.type.includes("mp4") ? "m4a" : audioBlob.type.includes("ogg") ? "ogg" : audioBlob.type.includes("wav") ? "wav" : audioBlob.type.includes("mpeg") ? "mp3" : "webm";
    form.append("audio", audioBlob, audioBlob.name || "voice." + ext);
  }

  const btn = $("#analyze");
  btn.disabled = true;
  btn.textContent = "Checking…";
  const out = $("#result");
  try {
    const res = await fetch("/api/analyze", { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Something went wrong");
    render(data);
  } catch (err) {
    out.innerHTML = `<p class="error">⚠️ ${esc(err.message)}</p>`;
    out.classList.remove("hidden");
  } finally {
    btn.disabled = false;
    btn.textContent = "Check this message";
  }
});

function render(d) {
  const L = LEVEL[d.risk_level] || LEVEL.suspicious;
  const flags = (d.red_flags || [])
    .map((f) => `<li><strong>${esc(f.signal)}</strong><span>${esc(f.explanation)}</span></li>`)
    .join("");
  const actions = (d.actions || []).map((a) => `<li>${esc(a)}</li>`).join("");
  const help = (d.helplines?.items || [])
    .map((h) =>
      h.href
        ? `<div>${esc(h.label)}: <a href="${esc(h.href)}" target="_blank" rel="noopener">${esc(h.value)}</a></div>`
        : `<div>${esc(h.label)} — ${esc(h.value)}</div>`
    )
    .join("");

  const out = $("#result");
  out.innerHTML = `
    <div class="verdict ${esc(d.risk_level)}">
      <div class="icon">${L.icon}</div>
      <div>
        <h2>${L.title} · ${d.risk_score}/100</h2>
        <div class="type">${esc(d.scam_type)}</div>
      </div>
    </div>
    <div class="meter"><div style="width:${d.risk_score}%;background:${L.color}"></div></div>
    <p class="summary">${esc(d.summary)}</p>
    ${flags ? `<h3>🚩 Warning signs</h3><ul class="flags">${flags}</ul>` : ""}
    ${actions ? `<h3>👉 What to do now</h3><ol class="actions">${actions}</ol>` : ""}
    ${help ? `<h3>📞 Report it (${esc(d.helplines.name)})</h3><div class="help">${help}</div>` : ""}
    ${d.transcript ? `<h3>📝 What we read / heard</h3><div class="transcript">${esc(d.transcript)}</div>` : ""}
    <div class="row">
      <button class="secondary" id="share">📤 Warn family & friends</button>
      <button class="secondary" id="again">↺ Check another</button>
    </div>
    <div class="mode">${d.mode === "gemini" ? "Analysed by Google Gemini" : "Offline checker (rule-based)"}${d.notice ? " · " + esc(d.notice) : ""}</div>
  `;
  out.classList.remove("hidden");
  out.scrollIntoView({ behavior: "smooth", block: "start" });

  $("#again").onclick = () => {
    out.classList.add("hidden");
    $("#text").value = "";
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
  $("#share").onclick = async () => {
    const msg = `${L.icon} ScamShield: ${L.title} (${d.risk_score}/100) — ${d.scam_type}\n${d.summary}\n\nCheck suspicious messages: ${location.origin}`;
    try {
      if (navigator.share) await navigator.share({ text: msg });
      else { await navigator.clipboard.writeText(msg); $("#share").textContent = "✔ Copied — paste it in WhatsApp"; }
    } catch { /* user cancelled */ }
  };
}
