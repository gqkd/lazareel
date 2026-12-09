// lazareel control panel. Everything that comes from the server is inserted with textContent, never as HTML.
"use strict";

const STRINGS = {
  it: {
    jobs: "Attività", items: "Reel", events: "Eventi", schedule: "Pianificazione (cron)",
    collect: "Raccolta (passi leggeri), un'espressione cron per riga", transcribe: "Trascrizione whisper, un'espressione per riga",
    cronhelp: "Formato cron a 5 campi: minuto ora giorno mese giorno-settimana. Esempio: 0 8-23 * * *",
    runCollect: "Raccogli ora", runTranscribe: "Trascrivi ora (whisper)", pause: "Metti in pausa l'automatico",
    resume: "Riprendi l'automatico", resumeGemini: "Riprendi Gemini", resumeClaude: "Riprendi Claude",
    enableNotify: "Attiva notifiche e suono", testNotify: "Prova notifica", notifyOn: "Notifiche attive",
    notifyDenied: "Notifiche bloccate dal browser: solo suono", save: "Salva e aggiorna crontab", reset: "Torna a config.yaml",
    sourcePanel: "Orari impostati dal pannello (hanno la precedenza su config.yaml).", sourceConfig: "Orari presi da config.yaml.",
    auto: "Automatico attivo", paused: "Automatico in pausa", whisperQueue: "Coda whisper", geminiPaused: "in pausa fino alle",
    claudePaused: "Claude in pausa fino alle", ytdlpOld: "yt-dlp vecchio", running: "in corso", finished: "finito, codice",
    showLog: "Log", retry: "Riprova", issue: "Issue", label: "Etichetta", video: "Video", status: "Stato", steps: "Passi",
    report: "Report", open: "apri", confirmWhisper: "whisper usa molta CPU per qualche minuto e può rallentare il PC. Avvio ora?",
    saved: "Salvato.", noItems: "Nessun reel ancora.", noEvents: "Nessun evento.", testTitle: "lazareel", testBody: "Notifica di prova",
    stepNames: { download: "D", vision: "V", transcribe: "T", report: "R", publish: "P" },
    stepHelp: "D download, V analisi video, T trascrizione, R report, P pubblicazione",
  },
  en: {
    jobs: "Jobs", items: "Reels", events: "Events", schedule: "Schedule (cron)",
    collect: "Collect (light steps), one cron expression per line", transcribe: "Whisper transcription, one expression per line",
    cronhelp: "5-field cron format: minute hour day month weekday. Example: 0 8-23 * * *",
    runCollect: "Collect now", runTranscribe: "Transcribe now (whisper)", pause: "Pause automatic runs",
    resume: "Resume automatic runs", resumeGemini: "Resume Gemini", resumeClaude: "Resume Claude",
    enableNotify: "Enable notifications and sound", testNotify: "Test notification", notifyOn: "Notifications on",
    notifyDenied: "Notifications blocked by the browser: sound only", save: "Save and update crontab", reset: "Back to config.yaml",
    sourcePanel: "Schedule set from the panel (it overrides config.yaml).", sourceConfig: "Schedule from config.yaml.",
    auto: "Automatic runs on", paused: "Automatic runs paused", whisperQueue: "Whisper queue", geminiPaused: "paused until",
    claudePaused: "Claude paused until", ytdlpOld: "old yt-dlp", running: "running", finished: "finished, exit code",
    showLog: "Log", retry: "Retry", issue: "Issue", label: "Label", video: "Video", status: "Status", steps: "Steps",
    report: "Report", open: "open", confirmWhisper: "whisper uses a lot of CPU for a few minutes and can slow the PC down. Start now?",
    saved: "Saved.", noItems: "No reels yet.", noEvents: "No events.", testTitle: "lazareel", testBody: "Test notification",
    stepNames: { download: "D", vision: "V", transcribe: "T", report: "R", publish: "P" },
    stepHelp: "D download, V video analysis, T transcription, R report, P publish",
  },
};

let S = STRINGS.it;
let token = "";
let lastEventId = 0;
let audio = null;
let shownLog = "";
const $ = (id) => document.getElementById(id);

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
    else if (key === "onclick") node.addEventListener("click", value);
    else if (key === "href") { if (/^https:\/\/github\.com\//.test(value)) { node.href = value; node.target = "_blank"; node.rel = "noopener noreferrer"; } }
    else node.setAttribute(key, value);
  }
  for (const child of children) node.append(child instanceof Node ? child : document.createTextNode(String(child ?? "")));
  return node;
}

function readToken() {
  const match = location.hash.match(/token=([A-Za-z0-9_-]+)/);
  if (match) {
    sessionStorage.setItem("lazareel-token", match[1]);
    history.replaceState(null, "", location.pathname);
  }
  token = sessionStorage.getItem("lazareel-token") || "";
}

async function api(path, body) {
  const options = { headers: { "X-Lazareel-Token": token } };
  if (body) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || response.statusText);
  return data;
}

function showError(message) {
  const box = $("error");
  box.textContent = message || "";
  box.classList.toggle("hidden", !message);
}

function clock(ts) {
  return new Date(ts * 1000).toLocaleString(undefined, { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

async function act(body, confirmText) {
  if (confirmText && !window.confirm(confirmText)) return;
  try {
    showError("");
    await api("/api/action", body);
    await refresh();
  } catch (err) {
    showError(err.message);
  }
}

// notifications

function beep() {
  if (!audio) return;
  const now = audio.currentTime;
  [880, 660].forEach((freq, i) => {
    const osc = audio.createOscillator();
    const gain = audio.createGain();
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0.0001, now + i * 0.18);
    gain.gain.exponentialRampToValueAtTime(0.25, now + i * 0.18 + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + i * 0.18 + 0.16);
    osc.connect(gain).connect(audio.destination);
    osc.start(now + i * 0.18);
    osc.stop(now + i * 0.18 + 0.17);
  });
}

function notify(title, body) {
  beep();
  if ("Notification" in window && Notification.permission === "granted") new Notification(title, { body });
}

async function enableNotifications() {
  audio = audio || new (window.AudioContext || window.webkitAudioContext)();
  await audio.resume();
  if ("Notification" in window && Notification.permission === "default") await Notification.requestPermission();
  localStorage.setItem("lazareel-notify", "1");
  renderNotify();
  notify(S.testTitle, S.testBody);
}

function renderNotify() {
  const box = $("notify");
  box.replaceChildren();
  const on = localStorage.getItem("lazareel-notify") === "1" && audio && audio.state === "running";
  if (!on) {
    box.append(el("button", { class: "primary", onclick: enableNotifications }, S.enableNotify));
    return;
  }
  const denied = "Notification" in window && Notification.permission !== "granted";
  box.append(el("span", { class: "muted" }, denied ? S.notifyDenied : S.notifyOn));
  box.append(el("button", { onclick: () => notify(S.testTitle, S.testBody) }, S.testNotify));
}

// rendering

function renderChips(state) {
  const chips = [el("span", { class: "chip " + (state.paused ? "warn" : "ok") }, state.paused ? S.paused : S.auto)];
  chips.push(el("span", { class: "chip" + (state.whisper_queue ? " warn" : "") }, `${S.whisperQueue}: ${state.whisper_queue}`));
  for (const g of state.gemini_models) {
    if (g.paused_until) chips.push(el("span", { class: "chip warn" }, `${g.model} ${S.geminiPaused} ${clock(g.paused_until)}`));
  }
  if (state.claude_paused_until) chips.push(el("span", { class: "chip warn" }, `${S.claudePaused} ${clock(state.claude_paused_until)}`));
  const old = state.ytdlp.age_days !== null && state.ytdlp.age_days > 30;
  chips.push(el("span", { class: "chip" + (old ? " warn" : "") }, `${old ? S.ytdlpOld + " " : "yt-dlp "}${state.ytdlp.version}`));
  $("chips").replaceChildren(...chips);
}

function renderActions(state) {
  const running = (name) => state.jobs[name] && state.jobs[name].running;
  $("actions").replaceChildren(
    el("button", { class: "primary", onclick: () => act({ action: "collect" }) }, S.runCollect),
    el("button", { onclick: () => act({ action: "transcribe" }, S.confirmWhisper) }, S.runTranscribe),
    el("button", { onclick: () => act({ action: state.paused ? "resume" : "pause" }) }, state.paused ? S.resume : S.pause),
    ...(state.gemini_models.some((g) => g.paused_until) ? [el("button", { onclick: () => act({ action: "resume_gemini" }) }, S.resumeGemini)] : []),
    ...(state.claude_paused_until ? [el("button", { onclick: () => act({ action: "resume_claude" }) }, S.resumeClaude)] : []),
  );
  for (const button of $("actions").querySelectorAll("button")) {
    if ((button.textContent === S.runCollect && running("collect")) || (button.textContent === S.runTranscribe && running("transcribe"))) button.disabled = true;
  }
}

function renderJobs(state) {
  const rows = Object.values(state.jobs).map((job) =>
    el("div", { class: "group" },
      el("span", { class: "chip" + (job.running ? " ok" : "") }, `${job.name}: ${job.running ? S.running : S.finished + " " + job.exit_code} (${clock(job.started)})`),
      el("button", { onclick: () => showLog(job.name) }, S.showLog)));
  $("jobs").replaceChildren(...rows);
  $("jobs-section").classList.toggle("hidden", rows.length === 0);
  if (shownLog) showLog(shownLog);
}

async function showLog(name) {
  shownLog = name;
  try {
    const data = await api(`/api/log?job=${encodeURIComponent(name)}`);
    const pre = $("joblog");
    pre.textContent = data.log;
    pre.classList.remove("hidden");
    pre.scrollTop = pre.scrollHeight;
  } catch (err) {
    showError(err.message);
  }
}

function renderItems(state) {
  const table = $("items");
  if (!state.items.length) {
    table.replaceChildren(el("tr", {}, el("td", {}, S.noItems)));
    return;
  }
  const head = el("tr", {}, ...[S.issue, S.label, S.video, S.status, S.steps, S.report, ""].map((h) => el("th", {}, h)));
  head.children[4].title = S.stepHelp;
  const rows = state.items.map((item) => {
    const steps = Object.entries(item.steps).map(([name, st]) =>
      el("span", { class: "step " + (st ? st.status : ""), title: `${name}: ${st ? st.status + (st.attempts ? " x" + st.attempts : "") : "-"}` }, S.stepNames[name]));
    const what = el("div", {});
    if (item.title) what.append(el("div", { class: "title" }, item.title), el("div", { class: "verdict" }, item.verdict || ""));
    else what.append(el("div", {}, `${item.platform || "-"} ${item.video_id || ""}`));
    if (item.error) what.append(el("div", { class: "error" }, item.error));
    const issue = item.issue_url ? el("a", { href: item.issue_url }, `#${item.issue}`) : el("span", {}, `#${item.issue}`);
    const report = item.report_url ? el("a", { href: item.report_url }, S.open) : el("span", { class: "muted" }, "-");
    const retry = item.status === "failed" ? el("button", { onclick: () => act({ action: "retry", issue: item.issue }) }, S.retry) : el("span");
    return el("tr", {}, el("td", {}, issue), el("td", {}, item.label || ""), el("td", {}, what), el("td", {}, item.status),
      el("td", { class: "steps" }, ...steps), el("td", {}, report), el("td", {}, retry));
  });
  table.replaceChildren(head, ...rows);
}

function eventItem(ev, fresh) {
  return el("li", { class: fresh ? "new" : "" }, el("time", {}, clock(ev.ts)), ev.message);
}

function renderSchedule(state) {
  $("schedule-source").textContent = state.schedule_source === "panel" ? S.sourcePanel : S.sourceConfig;
  const collect = $("sched-collect"), transcribe = $("sched-transcribe");
  if (document.activeElement !== collect) collect.value = state.schedule.collect.join("\n");
  if (document.activeElement !== transcribe) transcribe.value = state.schedule.transcribe.join("\n");
  const lines = (box) => box.value.split("\n").map((l) => l.trim()).filter(Boolean);
  $("schedule-actions").replaceChildren(
    el("button", { class: "primary", onclick: () => act({ action: "schedule", schedule: { collect: lines(collect), transcribe: lines(transcribe) } }) }, S.save),
    ...(state.schedule_source === "panel" ? [el("button", { onclick: () => act({ action: "schedule_reset" }) }, S.reset)] : []),
  );
}

async function refresh() {
  const state = await api("/api/state");
  if (STRINGS[state.lang] && S !== STRINGS[state.lang]) {
    S = STRINGS[state.lang];
    document.documentElement.lang = state.lang;
    renderStatic();
  }
  renderChips(state);
  renderActions(state);
  renderJobs(state);
  renderItems(state);
  renderSchedule(state);
  return state;
}

async function pollEvents() {
  try {
    const events = await api(`/api/events?after=${lastEventId}`);
    for (const ev of events) {
      lastEventId = Math.max(lastEventId, ev.id);
      $("events").prepend(eventItem(ev, true));
      notify("lazareel", ev.message);
    }
    if (events.length) await refresh();
    showError("");
  } catch (err) {
    showError(err.message);
  }
}

function renderStatic() {
  for (const [id, key] of [["t-jobs", "jobs"], ["t-items", "items"], ["t-events", "events"], ["t-schedule", "schedule"],
    ["t-collect", "collect"], ["t-transcribe", "transcribe"], ["t-cronhelp", "cronhelp"]]) $(id).textContent = S[key];
  renderNotify();
}

async function start() {
  readToken();
  renderStatic();
  try {
    const state = await refresh();
    lastEventId = state.last_event_id;  // the first load does not replay old events as notifications
    const recent = await api(`/api/events?after=${Math.max(0, lastEventId - 30)}`);
    const list = $("events");
    list.replaceChildren(...recent.reverse().map((ev) => eventItem(ev, false)));
    if (!recent.length) list.append(el("li", { class: "muted" }, S.noEvents));
  } catch (err) {
    showError(err.message);
  }
  setInterval(pollEvents, 5000);
  setInterval(() => refresh().catch((err) => showError(err.message)), 20000);
}

start();
