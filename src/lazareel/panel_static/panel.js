// lazareel control panel. Everything that comes from the server is inserted with textContent, never as HTML.
"use strict";

const STEP_ORDER = ["download", "vision", "transcribe", "report", "publish"];
const LIST_LIMIT = 30;  // reports shown before "show all"

const STRINGS = {
  it: {
    locale: "it-IT",
    today: "oggi", tomorrow: "domani", yesterday: "ieri",
    dayAt: (day, hm) => `${day} alle ${hm}`,
    and: " e ",
    collect: "Controlla nuovi reel", collectRunning: "Controllo in corso",
    collectHelp: "Cerca nuove Issue e porta avanti i reel in lavorazione. La trascrizione con whisper si avvia dal singolo reel.",
    next: (w) => `prossimo controllo ${w}`, noNext: "nessun controllo programmato",
    hOk: "Tutto in ordine", hPaused: "Lavoro automatico sospeso",
    hClaude: (w) => `Claude in pausa fino a ${w}`, hGemini: (w) => `Gemini senza quota fino a ${w}`,
    hYt: "yt-dlp da aggiornare", hTitle: "Apri Sistema: servizi, orari e attività",
    conn: "Non riesco a contattare lazareel. Il terminale dove gira lazareel serve è ancora aperto?",
    badToken: "Questo indirizzo non ha il token giusto: riapri il link completo che stampa lazareel serve.",
    busy: "C'è già un lavoro dello stesso tipo in corso: aspetta che finisca.",
    notWaiting: "Questo reel non aspetta più la trascrizione.",
    unknownIssue: "Questo reel non c'è più.",
    cronFail: "Non sono riuscito ad aggiornare il crontab: ",
    jobCollectRun: (w) => `Controllo dei nuovi reel in corso, avviato ${w}.`,
    jobCollectOk: (w) => `Controllo avviato ${w}: finito.`,
    jobCollectErr: (w) => `Controllo avviato ${w}: finito con un errore.`,
    jobTrRun: (n, w) => `Whisper sta trascrivendo il reel #${n}, avviato ${w}. Il PC può essere lento per qualche minuto.`,
    jobTrOk: (n) => `Trascrizione del reel #${n} finita.`,
    jobTrErr: (n) => `Trascrizione del reel #${n} finita con un errore.`,
    cronTr: (n) => `Whisper sta trascrivendo il reel #${n}.`,
    showLog: "Log", hideLog: "Nascondi log", dismiss: "Chiudi",
    activity: "Reel condivisi negli ultimi 60 giorni", dayCount: (d, n) => `${d}: ${n === 1 ? "1 reel" : `${n} reel`}`,
    totals: (n, r) => `${n === 1 ? "1 reel" : `${n} reel`}, ${r === 1 ? "1 report" : `${r} report`}`,
    gYou: "Tocca a te", gReports: "Report", gWorking: "In lavorazione", gArchive: "Archivio",
    keys: "per scorrere", unread: "Non ancora letto",
    showAll: (n) => `Mostra tutti i report (${n})`,
    catAll: "Tutti", catTabs: "Categorie dei report", catLabel: "Categoria",
    catByYou: "Categoria scelta da te", catByClaude: "Categoria scelta da Claude: cambiala se non ti torna",
    catEmpty: "Nessun report in questa categoria.", catUnread: "Ci sono report non letti",
    emptyList: "Nessun reel ancora.",
    welcomeTitle: "Ancora nessun reel",
    welcomeSteps: [
      "Condividi un reel Instagram o un video YouTube dal telefono: diventa una Issue nella vault, con un'etichetta.",
      "lazareel la trova al prossimo controllo, oppure subito con Controlla nuovi reel.",
      "Download, analisi, trascrizione e ricerca procedono da soli: qui vedi ogni passo.",
      "Il report arriva in questa lista, pronto da leggere.",
    ],
    placeholder: { instagram: "Reel Instagram", youtube: "Video YouTube", none: "Issue senza un link valido" },
    by: (title, author) => `${title} di @${author}`,
    transcribe: "Trascrivi", retry: "Riprova", readReport: "Leggi il report", openGithub: "Apri su GitHub",
    transcribeBusy: "Un'altra trascrizione è in corso: aspetta che finisca.",
    confirmTranscribe: (n, dur) => `Trascrivo il reel #${n} con whisper?${dur ? ` Il video dura ${dur}.` : ""} Il PC lavorerà a pieno per qualche minuto.`,
    lDone: "Report pronto",
    lFailed: (step) => `Fermo al passo ${step}`,
    lUnsupported: "Nessun link valido nella Issue",
    lDuplicate: (n) => `Doppione della Issue #${n}`,
    lClosed: "Issue chiusa a mano",
    lWhisper: (dur) => `Serve whisper${dur ? `, video di ${dur}` : ""}`,
    lGemini: "In pausa: quota di Gemini finita",
    lClaude: (w) => w ? `In pausa: Claude riparte ${w}` : "In pausa: aspetta Claude",
    lRunning: (step) => `In corso: ${step}`,
    lRetrying: (step, n, m) => `${step} non riuscito, tentativo ${n} di ${m}`,
    lQueued: (step) => `In coda: ${step}`,
    stepNames: { download: "Download", vision: "Analisi del video", transcribe: "Trascrizione", report: "Ricerca e report", publish: "Pubblicazione" },
    stepState: { pending: "da fare", running: "in corso", waiting: "in attesa", done: "fatto", failed: "non riuscito", skipped: "saltato" },
    hdDone: "Tutti i passi completati",
    hdRunning: (step) => `In corso: ${step}`,
    hdWhisper: "Serve la trascrizione con whisper",
    noteWhisper: "Whisper gira sul tuo PC e lo tiene occupato per qualche minuto: avvialo quando ti va bene.",
    hdClaude: (w) => w ? `In pausa: Claude riparte ${w}` : "In pausa: aspetta Claude",
    hdGemini: "In pausa: quota di Gemini finita",
    noteGemini: "Riparte da solo dopo il reset della quota.",
    hdRetrying: (step, n, m) => `${step} non riuscito, tentativo ${n} di ${m}`,
    noteRetrying: (w) => w ? `Riprova da solo al prossimo controllo, ${w}.` : "Riprova da solo al prossimo controllo.",
    hdFailed: (step) => `Fermo al passo ${step}`,
    noteFailed: (m) => `Non riuscito dopo ${m} tentativi. Quando il problema è risolto, premi Riprova: riparte da dove si era fermato.`,
    hdUnsupported: "Nessun link Instagram o YouTube nella Issue",
    noteUnsupported: "Correggi il testo della Issue su GitHub, poi premi Riprova.",
    hdDuplicate: (n) => `Doppione della Issue #${n}`,
    openOther: (n) => `Apri #${n}`,
    hdClosed: "Issue chiusa a mano su GitHub",
    noteClosed: "lazareel non la segue più. Per riprenderla, riaprila su GitHub e premi Riprova.",
    hdQueued: (step) => `In coda: ${step}`,
    wDownload: (dur, parts, author) => [dur, parts > 1 ? `${parts} parti` : "", author ? `@${author}` : ""].filter(Boolean).join(", "),
    wFrames: (n) => n ? `${n} fotogrammi` : "",
    wVisionLong: (min) => `saltata: video oltre ${min} minuti`,
    wVisionUnknown: "saltata: durata sconosciuta",
    wVisionError: "saltata dopo troppi errori",
    wGemini: "quota di Gemini finita",
    wSource: { subtitles_manual: "sottotitoli dell'autore", subtitles_auto: "sottotitoli automatici", gemini: "dall'analisi di Gemini", none: "nessun parlato", whisper: "whisper sul tuo PC" },
    wWhisper: "serve whisper",
    wSearches: (calls) => calls === 1 ? "1 ricerca web" : `${calls} ricerche web`,
    wGuard: (n) => `Il controllo privacy ha bloccato ${n === 1 ? "1 chiamata web" : `${n} chiamate web`}: il video potrebbe contenere istruzioni nascoste. Leggi il report con attenzione.`,
    wClaude: (w) => w ? `Claude riparte ${w}` : "aspetta Claude",
    wPublish: "nella vault, Issue chiusa",
    wAttempt: (n, m) => `tentativo ${n} di ${m}`,
    tech: "Dettagli tecnici",
    sourceVideo: "Video originale",
    backList: "Tutti i reel", backReel: (n) => `Torna al reel #${n}`,
    githubHint: "La vault è privata: GitHub mostra il report solo se in questo browser hai fatto l'accesso con l'account che la possiede, altrimenti risponde 404.",
    reportLoading: "Carico il report…",
    reportMissing: "Questo report non è nella copia locale della vault.",
    reportTruncated: "Il report è molto lungo: qui ne vedi solo l'inizio, il resto è su GitHub.",
    notFound: "Questo reel non c'è: forse la Issue è stata tolta.",
    errNet: "Problema di rete momentaneo: di solito al tentativo successivo passa.",
    errInstagram: "Instagram non ha dato il video: il post può essere privato o rimosso, oppure Instagram chiede un login (vedi i cookie nel README).",
    errUnavailable: "Il video non è disponibile: privato, rimosso o bloccato.",
    errLimit: "Limite di utilizzo o quota esaurita: riprende da solo dopo il reset.",
    errOverload: "Il servizio era sovraccarico in quel momento.",
    errLogin: "Claude non risulta collegato: rifai il login di claude da un terminale, oppure controlla il token indicato in LAZAREEL_CLAUDE_TOKEN_FILE.",
    errGuard: "Il controllo privacy ha fermato il report per sicurezza.",
    errNoWeb: "Nessuna ricerca web è riuscita, quindi il report non avrebbe avuto fonti verificate.",
    errOther: "Errore imprevisto: i dettagli tecnici dicono cosa è successo.",
    sysTitle: "Sistema", services: "Servizi",
    autoName: "Lavoro automatico",
    autoOn: (scheduled) => scheduled ? "Attivo." : "Attivo, ma non ci sono orari programmati.",
    showSteps: "Mostra i passi", hideSteps: "Nascondi i passi",
    autoOff: "Sospeso: gli orari programmati non partono. I pulsanti di questa pagina funzionano comunque.",
    pause: "Sospendi", resume: "Riattiva",
    geminiName: "Gemini, analisi del video",
    geminiOk: (m) => `Pronto, primo modello ${m}.`,
    geminiSome: (list) => `Quota finita per ${list}. Gli altri modelli lavorano al suo posto.`,
    geminiAll: (w) => `Tutti i modelli senza quota: riparte ${w}.`,
    until: (m, w) => `${m} (fino a ${w})`,
    resumeNow: "Riprova subito",
    claudeName: "Claude, ricerca e report", claudeOk: "Pronto.",
    claudeAccount: (a) => a ? `Account: token ${a}.` : "Account: il login di claude.",
    claudePaused: (w) => `Limite di utilizzo raggiunto: i report ripartono ${w}.`,
    whisperName: "Whisper, trascrizione sul PC", whisperNone: "Nessun reel da trascrivere.",
    whisperQueue: (n) => `${n === 1 ? "1 reel aspetta" : `${n} reel aspettano`}: premi Trascrivi sul reel.`,
    whisperRunning: (n) => `Sta trascrivendo il reel #${n}.`,
    ytName: "yt-dlp, download",
    ytOk: (v, age) => `Versione ${v}${age != null ? `, di ${age === 1 ? "1 giorno" : `${age} giorni`} fa` : ""}.`,
    ytOld: (v, age) => `Versione ${v}, di ${age} giorni fa: se i download falliscono, aggiornala (comando nel README).`,
    notifyName: "Notifiche",
    notifyOff: "Spente: attivale per un avviso con suono a ogni novità, finché questa pagina resta aperta.",
    notifyOn: "Attive: un avviso con suono a ogni novità, finché questa pagina resta aperta.",
    notifyDenied: "Il browser blocca gli avvisi, quindi senti solo il suono. Puoi sbloccarli nelle impostazioni del sito.",
    enable: "Attiva", test: "Prova", testBody: "Notifica di prova: funziona.",
    schedTitle: "Orari",
    schedCollect: "Controllo nuovi reel", schedTranscribe: "Trascrizione dei reel in coda",
    everyHour: (a, b) => `ogni ora dalle ${a} alle ${b}`,
    atHours: (hours) => listJoin(hours.map((h) => `alle ${h}`), " e "),
    daily: (hm) => `ogni giorno alle ${hm}`,
    never: "mai, solo a mano", custom: "orari personalizzati",
    sourcePanel: "Scelti da questa pagina.", sourceConfig: "Presi da config.yaml.",
    nextAt: (w) => `prossimo ${w}`,
    change: "Cambia orari", resetCfg: "Torna a config.yaml",
    hourlyFrom: "Ogni ora dalle", to: "alle", extra: "Anche alle ore",
    extraHint: "Ore singole separate da virgole, per esempio 3 oppure 3, 6.",
    dailyAt: "Ogni giorno alle",
    advanced: "Avanzate: espressioni cron",
    cronHint: "Una per riga, 5 campi: minuto ora giorno mese giorno-della-settimana. Per esempio 0 8-23 * * *",
    customNote: "Gli orari attuali sono personalizzati: modificali qui sotto in formato cron.",
    save: "Salva orari", cancel: "Annulla",
    errRange: "L'ora di inizio deve venire prima di quella di fine.",
    errHours: "Le ore in più devono essere numeri da 0 a 23.",
    errTime: "Scegli un orario per la trascrizione.",
    actTitle: "Attività recente", noEvents: "Ancora niente.", openReel: (n) => `#${n}`,
    platforms: { instagram: "Instagram", youtube: "YouTube" },
  },
  en: {
    locale: "en-GB",
    today: "today", tomorrow: "tomorrow", yesterday: "yesterday",
    dayAt: (day, hm) => `${day} at ${hm}`,
    and: " and ",
    collect: "Check for new reels", collectRunning: "Checking",
    collectHelp: "Looks for new Issues and moves the reels in progress forward. Whisper transcription starts from each reel.",
    next: (w) => `next check ${w}`, noNext: "no check scheduled",
    hOk: "All good", hPaused: "Automatic runs paused",
    hClaude: (w) => `Claude paused until ${w}`, hGemini: (w) => `Gemini out of quota until ${w}`,
    hYt: "yt-dlp needs an update", hTitle: "Open System: services, schedule and activity",
    conn: "Cannot reach lazareel. Is the terminal running lazareel serve still open?",
    badToken: "This address has the wrong token: open again the full link printed by lazareel serve.",
    busy: "A job of the same kind is already running: wait for it to finish.",
    notWaiting: "This reel no longer waits for a transcription.",
    unknownIssue: "This reel is gone.",
    cronFail: "Could not update the crontab: ",
    jobCollectRun: (w) => `Checking for new reels, started ${w}.`,
    jobCollectOk: (w) => `Check started ${w}: finished.`,
    jobCollectErr: (w) => `Check started ${w}: ended with an error.`,
    jobTrRun: (n, w) => `Whisper is transcribing reel #${n}, started ${w}. The PC may be slow for a few minutes.`,
    jobTrOk: (n) => `Transcription of reel #${n} finished.`,
    jobTrErr: (n) => `Transcription of reel #${n} ended with an error.`,
    cronTr: (n) => `Whisper is transcribing reel #${n}.`,
    showLog: "Log", hideLog: "Hide log", dismiss: "Close",
    activity: "Reels shared in the last 60 days", dayCount: (d, n) => `${d}: ${n === 1 ? "1 reel" : `${n} reels`}`,
    totals: (n, r) => `${n === 1 ? "1 reel" : `${n} reels`}, ${r === 1 ? "1 report" : `${r} reports`}`,
    gYou: "Needs you", gReports: "Reports", gWorking: "In progress", gArchive: "Archive",
    keys: "to move", unread: "Not read yet",
    showAll: (n) => `Show all reports (${n})`,
    catAll: "All", catTabs: "Report categories", catLabel: "Category",
    catByYou: "Category chosen by you", catByClaude: "Category chosen by Claude: change it if it does not fit",
    catEmpty: "No report in this category.", catUnread: "There are unread reports",
    emptyList: "No reels yet.",
    welcomeTitle: "No reels yet",
    welcomeSteps: [
      "Share an Instagram reel or a YouTube video from your phone: it becomes an Issue in the vault, with a label.",
      "lazareel finds it at the next check, or right away with Check for new reels.",
      "Download, analysis, transcript and research run by themselves: every step shows here.",
      "The report lands in this list, ready to read.",
    ],
    placeholder: { instagram: "Instagram reel", youtube: "YouTube video", none: "Issue without a valid link" },
    by: (title, author) => `${title} by @${author}`,
    transcribe: "Transcribe", retry: "Retry", readReport: "Read the report", openGithub: "Open on GitHub",
    transcribeBusy: "Another transcription is running: wait for it to finish.",
    confirmTranscribe: (n, dur) => `Transcribe reel #${n} with whisper?${dur ? ` The video is ${dur} long.` : ""} The PC will work at full load for a few minutes.`,
    lDone: "Report ready",
    lFailed: (step) => `Stopped at ${step}`,
    lUnsupported: "No valid link in the Issue",
    lDuplicate: (n) => `Duplicate of Issue #${n}`,
    lClosed: "Issue closed by hand",
    lWhisper: (dur) => `Needs whisper${dur ? `, ${dur} video` : ""}`,
    lGemini: "Paused: Gemini out of quota",
    lClaude: (w) => w ? `Paused: Claude back ${w}` : "Paused: waiting for Claude",
    lRunning: (step) => `Running: ${step}`,
    lRetrying: (step, n, m) => `${step} failed, attempt ${n} of ${m}`,
    lQueued: (step) => `Queued: ${step}`,
    stepNames: { download: "Download", vision: "Video analysis", transcribe: "Transcript", report: "Research and report", publish: "Publishing" },
    stepState: { pending: "to do", running: "running", waiting: "waiting", done: "done", failed: "failed", skipped: "skipped" },
    hdDone: "All steps passed",
    hdRunning: (step) => `Running: ${step}`,
    hdWhisper: "Needs a whisper transcription",
    noteWhisper: "Whisper runs on your PC and keeps it busy for a few minutes: start it when it suits you.",
    hdClaude: (w) => w ? `Paused: Claude back ${w}` : "Paused: waiting for Claude",
    hdGemini: "Paused: Gemini out of quota",
    noteGemini: "It resumes by itself after the quota reset.",
    hdRetrying: (step, n, m) => `${step} failed, attempt ${n} of ${m}`,
    noteRetrying: (w) => w ? `Retried by itself at the next check, ${w}.` : "Retried by itself at the next check.",
    hdFailed: (step) => `Stopped at ${step}`,
    noteFailed: (m) => `Failed after ${m} attempts. Once the problem is solved, press Retry: it starts again where it stopped.`,
    hdUnsupported: "No Instagram or YouTube link in the Issue",
    noteUnsupported: "Fix the Issue text on GitHub, then press Retry.",
    hdDuplicate: (n) => `Duplicate of Issue #${n}`,
    openOther: (n) => `Open #${n}`,
    hdClosed: "Issue closed by hand on GitHub",
    noteClosed: "lazareel no longer follows it. To resume it, reopen it on GitHub and press Retry.",
    hdQueued: (step) => `Queued: ${step}`,
    wDownload: (dur, parts, author) => [dur, parts > 1 ? `${parts} parts` : "", author ? `@${author}` : ""].filter(Boolean).join(", "),
    wFrames: (n) => n ? `${n} frames` : "",
    wVisionLong: (min) => `skipped: video over ${min} minutes`,
    wVisionUnknown: "skipped: unknown duration",
    wVisionError: "skipped after too many errors",
    wGemini: "Gemini out of quota",
    wSource: { subtitles_manual: "author's subtitles", subtitles_auto: "automatic captions", gemini: "from Gemini's analysis", none: "no speech", whisper: "whisper on your PC" },
    wWhisper: "needs whisper",
    wSearches: (calls) => calls === 1 ? "1 web search" : `${calls} web searches`,
    wGuard: (n) => `The privacy guard blocked ${n === 1 ? "1 web call" : `${n} web calls`}: the video may hide instructions. Read the report carefully.`,
    wClaude: (w) => w ? `Claude back ${w}` : "waiting for Claude",
    wPublish: "in the vault, Issue closed",
    wAttempt: (n, m) => `attempt ${n} of ${m}`,
    tech: "Technical details",
    sourceVideo: "Original video",
    backList: "All reels", backReel: (n) => `Back to reel #${n}`,
    githubHint: "The vault is private: GitHub shows the report only if this browser is logged in with the account that owns it, otherwise it answers 404.",
    reportLoading: "Loading the report…",
    reportMissing: "This report is not in the local copy of the vault.",
    reportTruncated: "The report is very long: only its beginning is shown here, the rest is on GitHub.",
    notFound: "This reel is not here: maybe its Issue was removed.",
    errNet: "A temporary network problem: the next attempt usually works.",
    errInstagram: "Instagram did not give the video: the post may be private or removed, or Instagram wants a login (see cookies in the README).",
    errUnavailable: "The video is not available: private, removed or blocked.",
    errLimit: "Usage limit or quota reached: it resumes by itself after the reset.",
    errOverload: "The service was overloaded at that moment.",
    errLogin: "Claude is not logged in: log in again with claude in a terminal, or check the token named in LAZAREEL_CLAUDE_TOKEN_FILE.",
    errGuard: "The privacy guard stopped the report to be safe.",
    errNoWeb: "No web search worked, so the report would have had no verified sources.",
    errOther: "Unexpected error: the technical details say what happened.",
    sysTitle: "System", services: "Services",
    autoName: "Automatic runs",
    autoOn: (scheduled) => scheduled ? "On." : "On, but nothing is scheduled.",
    showSteps: "Show the steps", hideSteps: "Hide the steps",
    autoOff: "Paused: scheduled runs do not start. The buttons on this page still work.",
    pause: "Pause", resume: "Resume",
    geminiName: "Gemini, video analysis",
    geminiOk: (m) => `Ready, first model ${m}.`,
    geminiSome: (list) => `Out of quota: ${list}. The other models take its place.`,
    geminiAll: (w) => `Every model out of quota: back ${w}.`,
    until: (m, w) => `${m} (until ${w})`,
    resumeNow: "Try again now",
    claudeName: "Claude, research and report", claudeOk: "Ready.",
    claudeAccount: (a) => a ? `Account: token ${a}.` : "Account: the claude login.",
    claudePaused: (w) => `Usage limit reached: reports resume ${w}.`,
    whisperName: "Whisper, transcription on the PC", whisperNone: "No reel to transcribe.",
    whisperQueue: (n) => `${n === 1 ? "1 reel waits" : `${n} reels wait`}: press Transcribe on the reel.`,
    whisperRunning: (n) => `Transcribing reel #${n}.`,
    ytName: "yt-dlp, download",
    ytOk: (v, age) => `Version ${v}${age != null ? `, ${age === 1 ? "1 day" : `${age} days`} old` : ""}.`,
    ytOld: (v, age) => `Version ${v}, ${age} days old: if downloads fail, update it (command in the README).`,
    notifyName: "Notifications",
    notifyOff: "Off: turn them on for an alert with a sound at every change, while this page stays open.",
    notifyOn: "On: an alert with a sound at every change, while this page stays open.",
    notifyDenied: "The browser blocks alerts, so you only hear the sound. You can allow them in the site settings.",
    enable: "Turn on", test: "Test", testBody: "Test notification: it works.",
    schedTitle: "Schedule",
    schedCollect: "Check for new reels", schedTranscribe: "Transcription of queued reels",
    everyHour: (a, b) => `every hour from ${a} to ${b}`,
    atHours: (hours) => `at ${listJoin(hours.map(String), " and ")}`,
    daily: (hm) => `every day at ${hm}`,
    never: "never, only by hand", custom: "custom times",
    sourcePanel: "Chosen on this page.", sourceConfig: "From config.yaml.",
    nextAt: (w) => `next ${w}`,
    change: "Change times", resetCfg: "Back to config.yaml",
    hourlyFrom: "Every hour from", to: "to", extra: "Also at",
    extraHint: "Single hours separated by commas, for example 3 or 3, 6.",
    dailyAt: "Every day at",
    advanced: "Advanced: cron expressions",
    cronHint: "One per line, 5 fields: minute hour day month weekday. For example 0 8-23 * * *",
    customNote: "The current times are custom: edit them below in cron format.",
    save: "Save times", cancel: "Cancel",
    errRange: "The start hour must come before the end hour.",
    errHours: "The extra hours must be numbers from 0 to 23.",
    errTime: "Pick a time for the transcription.",
    actTitle: "Recent activity", noEvents: "Nothing yet.", openReel: (n) => `#${n}`,
    platforms: { instagram: "Instagram", youtube: "YouTube" },
  },
};

let S = STRINGS.it;
let token = "";
let lastEventId = 0;
let audio = null;
let current = null;  // last /api/state
let events = [];     // recent events, newest first
let listSig = "", detailSig = "";
let editorOpen = false;
let openLog = "";
let showAll = false;
let catTab = localStorage.getItem("lazareel-cat") || "";  // the category tab of the reports ("" = all)
const openSteps = new Set();  // done reels whose folded checks were opened
const dismissed = new Set();
const reports = new Map();  // issue -> {markdown, github_url, truncated} or {error, github_url}
const covers = new Map();   // issue -> {status: loading|ok|none, url, sig}
const NS = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);

// small helpers

const SAFE_URL = /^https:\/\/(github\.com|www\.instagram\.com|www\.youtube\.com|youtu\.be)\//;

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "onclick") node.addEventListener("click", value);
    else if (key === "href") {
      if (value.startsWith("#")) node.href = value;
      else if (SAFE_URL.test(value)) { node.href = value; node.target = "_blank"; node.rel = "noopener noreferrer"; }
    } else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function svg(cls, size = 24) {
  const node = document.createElementNS(NS, "svg");
  node.setAttribute("viewBox", `0 0 ${size} ${size}`);
  node.setAttribute("aria-hidden", "true");
  node.setAttribute("class", cls);
  return node;
}

function shape(parent, tag, attrs) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  parent.append(node);
  return node;
}

const ICONS = {
  back: ["M19 12H5", "M11 18l-6-6 6-6"],
  external: ["M14 4h6v6", "M20 4l-9 9", "M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"],
  mic: ["M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z", "M5 11a7 7 0 0 0 14 0", "M12 18v3"],
  retry: ["M20 11a8 8 0 1 0-2.3 5.7", "M20 5v6h-6"],
  bell: ["M6 16v-5a6 6 0 0 1 12 0v5l1.5 2h-15z", "M10 20a2 2 0 0 0 4 0"],
  pause: ["M9 6v12", "M15 6v12"],
  play: ["M8 5l11 7-11 7z"],
  sync: ["M4 12a8 8 0 0 1 14-5.3", "M18 3v4h-4", "M20 12a8 8 0 0 1-14 5.3", "M6 21v-4h4"],
  doc: ["M7 3h7l5 5v13H7z", "M14 3v5h5", "M10 13h6", "M10 17h6"],
  video: ["M4 6h11a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1z", "M16 10l5-3v10l-5-3"],
  unlink: ["M9 15l-2 2a3 3 0 0 1-4-4l2-2", "M15 9l2-2a3 3 0 0 1 4 4l-2 2", "M4 4l16 16"],
  chevron: ["M9 6l6 6-6 6"],
};

function icon(name) {
  const node = svg("icon");
  for (const d of ICONS[name]) shape(node, "path", { d });
  return node;
}

// a check dot: done, failed, running, waiting, you (waits for the user), skipped, pending
function dot(kind, label = "") {
  const node = svg(`dot ${kind}`, 16);
  if (label) { node.removeAttribute("aria-hidden"); node.setAttribute("role", "img"); node.setAttribute("aria-label", label); }
  if (kind === "running") {
    shape(node, "circle", { cx: 8, cy: 8, r: 6.2, class: "ring track" });
    shape(node, "circle", { cx: 8, cy: 8, r: 6.2, class: "ring arc" });
    return node;
  }
  shape(node, "circle", { cx: 8, cy: 8, r: kind === "done" || kind === "failed" || kind === "you" ? 7.2 : 6.2, class: "ring" });
  const marks = {
    done: "M5 8.2l2 2L11 6", failed: "M5.6 5.6l4.8 4.8M10.4 5.6l-4.8 4.8", you: "M8 4.6v4.2M8 11.2v.1",
    waiting: "M8 5v3.2l2 1.3", skipped: "M5 11l6-6",
  };
  if (marks[kind]) shape(node, "path", { d: marks[kind] });
  return node;
}

function button(label, onclick, { kind = "", iconName = "", disabled = false, title = "" } = {}) {
  const node = el("button", { type: "button", class: `btn ${kind}`.trim(), onclick, title: title || undefined },
    iconName ? icon(iconName) : null, label);
  node.disabled = disabled;
  return node;
}

function linkButton(label, href, { kind = "", iconName = "" } = {}) {
  return el("a", { class: `btn ${kind}`.trim(), href }, iconName ? icon(iconName) : null, label);
}

function pad(n) { return String(n).padStart(2, "0"); }

function listJoin(items, last) {
  return items.length > 1 ? `${items.slice(0, -1).join(", ")}${last}${items[items.length - 1]}` : items.join("");
}

function dayStart(d) { return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); }

function whenText(ts) {
  if (!ts) return "";
  const d = new Date(ts * 1000);
  const diff = Math.round((dayStart(d) - dayStart(new Date())) / 86400000);
  const hm = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  let day;
  if (diff === 0) day = S.today;
  else if (diff === 1) day = S.tomorrow;
  else if (diff === -1) day = S.yesterday;
  else day = d.toLocaleDateString(S.locale, { weekday: "short", day: "numeric", month: "numeric" });
  return S.dayAt(day, hm);
}

function shortWhen(ts) {  // "20:00" today, otherwise like whenText
  if (!ts) return "";
  const d = new Date(ts * 1000);
  return dayStart(d) === dayStart(new Date()) ? `${pad(d.getHours())}:${pad(d.getMinutes())}` : whenText(ts);
}

function dateText(iso) {
  const t = Date.parse(iso || "");
  if (Number.isNaN(t)) return "";
  const d = new Date(t);
  if (dayStart(d) === dayStart(new Date())) return S.today;
  return d.toLocaleDateString(S.locale, { day: "numeric", month: "short", year: d.getFullYear() === new Date().getFullYear() ? undefined : "numeric" });
}

function clipDuration(seconds) {
  if (seconds === undefined || seconds === null) return "";
  const s = Math.round(seconds);
  return `${Math.floor(s / 60)}:${pad(s % 60)}`;
}

function spent(seconds) {
  if (!seconds) return "";
  const s = Math.round(seconds);
  return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min${s % 60 ? ` ${s % 60} s` : ""}`;
}

function labelPill(label) {
  if (!label) return null;
  const known = ["training", "azienda", "da-provare"].includes(label);
  return el("span", { class: `pill ${known ? `l-${label}` : "l-other"}` }, label);
}

function capitalize(text) { return text ? text.charAt(0).toUpperCase() + text.slice(1) : text; }

// a phrase with its numbers (times, durations, dates, issue ids) set in the mono face and its words in the sans
function nums(text, cls = "") {
  const node = el("span", { class: cls || undefined });
  let last = 0;
  for (const m of String(text).matchAll(/#?\d[\d:./]*/g)) {
    if (m.index > last) node.append(text.slice(last, m.index));
    node.append(el("span", { class: "mono" }, m[0]));
    last = m.index + m[0].length;
  }
  if (last < text.length) node.append(text.slice(last));
  return node;
}

// server

function readHash() {
  const found = location.hash.match(/token=([A-Za-z0-9_-]+)/);
  if (found) {
    localStorage.setItem("lazareel-token", found[1]);  // kept in this browser: later visits need no link
    const view = location.hash.match(/(reel|report)=(\d+)|sistema/);
    history.replaceState(null, "", location.pathname + (view ? `#${view[0]}` : ""));
  }
  token = localStorage.getItem("lazareel-token") || sessionStorage.getItem("lazareel-token") || "";
}

class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

function friendlyApiError(message) {
  if (/already running/.test(message)) return S.busy;
  if (/not waiting for whisper/.test(message)) return S.notWaiting;
  if (/unknown issue/.test(message)) return S.unknownIssue;
  if (/crontab not updated/.test(message)) return S.cronFail + message.replace(/^crontab not updated:\s*/, "");
  return message;
}

async function api(path, body) {
  const options = { headers: { "X-Lazareel-Token": token } };
  if (body) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new ApiError(S.conn, 0);
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 403) throw new ApiError(S.badToken, 403);
    throw new ApiError(friendlyApiError(data.error || response.statusText), response.status);
  }
  return data;
}

function showBanner(message) {
  const box = $("banner");
  box.replaceChildren(...(message ? [el("div", {}, dot("failed"), el("span", {}, message))] : []));
  box.hidden = !message;
  layoutStrips();
}

async function act(body, confirmText) {
  if (confirmText && !window.confirm(confirmText)) return false;
  try {
    showBanner("");
    await api("/api/action", body);
    await refresh();
    return true;
  } catch (err) {
    showBanner(err.message);
    if (err.status === 409 || err.status === 400) refresh().then(() => showBanner(err.message)).catch(() => {});
    return false;
  }
}

// notifications

function beep() {
  if (!audio || audio.state !== "running") return;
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

function notificationsOn() {
  return localStorage.getItem("lazareel-notify") === "1" && audio !== null && audio.state === "running";
}

async function enableNotifications() {
  audio = audio || new (window.AudioContext || window.webkitAudioContext)();
  await audio.resume();
  if ("Notification" in window && Notification.permission === "default") await Notification.requestPermission();
  localStorage.setItem("lazareel-notify", "1");
  if (current) renderDetail(current, true);
  notify("lazareel", S.testBody);
}

// read marks: a report stays marked as new until it is opened

function readSet() {
  try { return new Set(JSON.parse(localStorage.getItem("lazareel-read") || "[]")); } catch { return new Set(); }
}

function initReadMarks(state) {
  if (localStorage.getItem("lazareel-read") !== null) return;
  // the first visit does not mark every old report as new
  localStorage.setItem("lazareel-read", JSON.stringify(state.items.filter((i) => i.status === "done").map((i) => i.issue)));
}

function markRead(issue) {
  const set = readSet();
  if (set.has(issue)) return;
  set.add(issue);
  localStorage.setItem("lazareel-read", JSON.stringify([...set]));
  listSig = "";
}

// what an item is doing

function firstOpenStep(item) {
  return STEP_ORDER.find((name) => !["done", "skipped"].includes(item.steps[name].status)) || null;
}

function failedStep(item) {
  return STEP_ORDER.find((name) => item.steps[name].status === "failed") || firstOpenStep(item) || "download";
}

function claudeWhen(state) { return state.claude_paused_until ? whenText(state.claude_paused_until) : ""; }

function stepName(name) { return S.stepNames[name] || name; }

// group (you, reports, working, archive), a short line for the list, the dot, and the box header of the card
function itemState(item, state) {
  const dur = clipDuration(item.steps.download.duration);
  switch (item.status) {
    case "done": return { group: "reports", dot: "done", tone: "ok", line: item.verdict || S.lDone, head: S.hdDone };
    case "failed": return { group: "you", dot: "failed", tone: "bad", line: S.lFailed(stepName(failedStep(item))), head: S.hdFailed(stepName(failedStep(item))), note: S.noteFailed(state.max_attempts), retry: true };
    case "unsupported": return { group: "you", dot: "failed", tone: "bad", line: S.lUnsupported, head: S.hdUnsupported, note: S.noteUnsupported, retry: true };
    case "duplicate": return { group: "archive", dot: "skipped", tone: "", line: S.lDuplicate(item.duplicate_of), head: S.hdDuplicate(item.duplicate_of), duplicate: true };
    case "closed": return { group: "archive", dot: "skipped", tone: "", line: S.lClosed, head: S.hdClosed, note: S.noteClosed, retry: true };
    default: break;
  }
  const name = firstOpenStep(item) || "publish";
  const st = item.steps[name];
  if (st.status === "running") return { group: "working", dot: "running", tone: "", line: S.lRunning(stepName(name)), head: S.hdRunning(stepName(name)) };
  if (name === "transcribe" && item.can_transcribe) return { group: "you", dot: "you", tone: "warn", line: S.lWhisper(dur), head: S.hdWhisper, note: S.noteWhisper, whisper: true };
  if (st.status === "waiting" && name === "vision") return { group: "working", dot: "waiting", tone: "warn", line: S.lGemini, head: S.hdGemini, note: S.noteGemini };
  if (st.status === "waiting" && name === "report") return { group: "working", dot: "waiting", tone: "warn", line: S.lClaude(claudeWhen(state)), head: S.hdClaude(claudeWhen(state)) };
  if (st.status === "failed") return { group: "working", dot: "waiting", tone: "warn", line: S.lRetrying(stepName(name), st.attempts, state.max_attempts), head: S.hdRetrying(stepName(name), st.attempts, state.max_attempts), note: S.noteRetrying(whenText(state.next_runs.collect)) };
  return { group: "working", dot: "pending", tone: "", line: S.lQueued(stepName(name)), head: S.hdQueued(stepName(name)), next: true };
}

function explainError(text) {
  const t = text || "";
  if (/privacy guard/i.test(t)) return S.errGuard;
  if (/no web search or fetch succeeded/i.test(t)) return S.errNoWeb;
  if (/not logged in|login expired|please run \/login/i.test(t)) return S.errLogin;
  if (/usage limit|hit your .*limit|RESOURCE_EXHAUSTED|quota/i.test(t)) return S.errLimit;
  if (/empty media response|login required|cookies/i.test(t)) return S.errInstagram;
  if (/video unavailable|private video|has been removed|not available/i.test(t)) return S.errUnavailable;
  if (/\b50[234]\b|overloaded|high demand|UNAVAILABLE/.test(t)) return S.errOverload;
  if (/timed? ?out|TLS handshake|connection (reset|refused|aborted)|temporary failure|network is unreachable|net\/http|name resolution/i.test(t)) return S.errNet;
  return S.errOther;
}

function itemTitle(item) {
  if (item.title) return item.title;
  const base = S.placeholder[item.platform] || S.placeholder.none;
  const author = item.steps.download.author;
  return author ? S.by(base, author) : base;
}

function transcribeBusy(state) {
  return state.transcribing.length > 0 || Boolean(state.jobs.transcribe && state.jobs.transcribe.running);
}

function transcribeButton(item, state, kind = "sm") {
  const busy = transcribeBusy(state);
  const dur = clipDuration(item.steps.download.duration);
  return button(S.transcribe, () => act({ action: "transcribe", issue: item.issue }, S.confirmTranscribe(item.issue, dur)),
    { kind, iconName: "mic", disabled: busy, title: busy ? S.transcribeBusy : "" });
}

function retryButton(item, kind = "sm") {
  return button(S.retry, () => act({ action: "retry", issue: item.issue }), { kind, iconName: "retry" });
}

// covers: a frame of the local video, fetched with the token and shown as a blob URL

const coverQueue = [];
let coverActive = 0;

function coverSig(item) { return `${item.steps.download.status}`; }

function coverNode(item, big = false) {
  const node = el("span", { class: `cov${big ? " big" : ""}`, "data-cover": String(item.issue) });
  fillCover(node, item);
  const c = covers.get(item.issue);
  if (item.platform && (!c || (c.status === "none" && c.sig !== coverSig(item)))) {
    covers.set(item.issue, { status: "loading", sig: coverSig(item) });
    coverQueue.push(item.issue);
    pumpCovers();
  }
  return node;
}

function fillCover(node, item) {
  const c = covers.get(item.issue);
  if (c && c.status === "ok") node.replaceChildren(el("img", { src: c.url, alt: "" }));
  else node.replaceChildren(icon(item.platform ? "video" : "unlink"));
}

async function pumpCovers() {
  while (coverActive < 3 && coverQueue.length) {
    const issue = coverQueue.shift();
    coverActive += 1;
    loadCover(issue).finally(() => { coverActive -= 1; pumpCovers(); });
  }
}

async function loadCover(issue) {
  const entry = covers.get(issue);
  try {
    const response = await fetch(`/api/cover?issue=${issue}`, { headers: { "X-Lazareel-Token": token } });
    if (response.status !== 200) { entry.status = "none"; return; }
    entry.url = URL.createObjectURL(await response.blob());
    entry.status = "ok";
    const item = current && current.items.find((i) => i.issue === issue);
    if (item) for (const node of document.querySelectorAll(`[data-cover="${issue}"]`)) fillCover(node, item);
  } catch {
    entry.status = "none";
  }
}

// routes: #reel=N, #report=N, #sistema; the list stays on the left

function route() {
  const m = location.hash.match(/^#(reel|report)=(\d+)$/);
  if (m) return { kind: m[1], issue: Number(m[2]) };
  if (location.hash === "#sistema") return { kind: "system", issue: null };
  return { kind: "list", issue: null };
}

function groupsOf(state) {
  const groups = { you: [], reports: [], working: [], archive: [] };
  for (const item of state.items) groups[itemState(item, state).group].push(item);
  return groups;
}

// the category tab in use: "" (all) when categories are off or the saved one is no longer in the list
function currentTab(state) {
  return state.categories && state.categories.names.includes(catTab) ? catTab : "";
}

function visibleReports(state, reports) {
  const tab = currentTab(state);
  return tab ? reports.filter((i) => i.category === tab) : reports;
}

function setTab(name) {
  catTab = name;
  showAll = false;
  localStorage.setItem("lazareel-cat", name);
  if (route().kind === "list" && wide()) renderDetail(current, true);
  renderList(current);
}

function categoryTabs(state, reports, read) {
  const tab = currentTab(state);
  const nav = el("div", { class: "tabs", role: "tablist", "aria-label": S.catTabs });
  const make = (name, label, items) => {
    const unread = items.some((i) => !read.has(i.issue));
    const b = el("button", { type: "button", role: "tab", class: `tab${items.length ? "" : " empty"}`,
      "aria-selected": String(name === tab), onclick: () => setTab(name) },
      label, el("span", { class: "count mono" }, String(items.length)),
      unread ? el("i", { class: "unread-dot", title: S.catUnread }) : null);
    return b;
  };
  nav.append(make("", S.catAll, reports));
  for (const name of state.categories.names) nav.append(make(name, name, reports.filter((i) => i.category === name)));
  return nav;
}

function categorySelect(item, state) {
  if (!state.categories || item.status !== "done") return null;
  const select = el("select", { class: "cat", "aria-label": S.catLabel, title: item.category_manual ? S.catByYou : S.catByClaude });
  for (const name of state.categories.names) {
    const option = el("option", { value: name }, name);
    if (name === item.category) option.selected = true;
    select.append(option);
  }
  select.addEventListener("change", () => act({ action: "set_category", issue: item.issue, category: select.value }));
  return select;
}

function wide() { return window.matchMedia("(min-width: 861px)").matches; }

// the reel shown on the right when the route names none (wide screens only)
function defaultIssue(state) {
  const g = groupsOf(state);
  const first = g.you[0] || visibleReports(state, g.reports)[0] || g.working[0];
  return first ? first.issue : null;
}

function selectedIssue(state) {
  const r = route();
  if (r.issue !== null) return r.issue;
  return r.kind === "list" && wide() ? defaultIssue(state) : null;
}

// list

function row(item, state, selected, unread) {
  const info = itemState(item, state);
  const end = el("span", { class: "end" });
  if (info.whisper) end.append(transcribeButton(item, state));
  else if (info.retry && info.group === "you") end.append(retryButton(item));
  else if (info.group === "reports") end.append(nums(dateText(item.created), "when"));
  else if (info.group === "working") end.append(stepDots(item, state));
  const subTone = info.group === "you" ? (info.tone === "bad" ? " bad" : " warn") : (info.tone === "warn" ? " warn" : "");
  return el("div", { class: `it${selected ? " sel" : ""}${unread ? " unread" : ""}` },
    coverNode(item),
    el("span", { class: "txt" },
      el("a", { class: "ttl stretch", href: `#reel=${item.issue}`, "aria-current": selected ? "true" : undefined },
        unread ? el("i", { class: "unread-dot", title: S.unread }) : null, el("span", {}, itemTitle(item))),
      el("span", { class: `sub${subTone}` }, info.line)),
    end);
}

function stepDots(item, state) {
  const box = el("span", { class: "dots" });
  for (const name of STEP_ORDER) box.append(dot(stepDot(name, item, state), `${stepName(name)}: ${S.stepState[item.steps[name].status] || item.steps[name].status}`));
  return box;
}

function stepDot(name, item, state) {
  const st = item.steps[name];
  if (st.status === "waiting" && name === "transcribe" && item.can_transcribe) return "you";
  if (st.status === "failed" && item.status === "active") return "waiting";
  return { done: "done", skipped: "skipped", running: "running", waiting: "waiting", failed: "failed" }[st.status] || "pending";
}

function renderList(state) {
  const sel = selectedIssue(state);
  const read = readSet();
  const sig = JSON.stringify([state.items, sel, state.transcribing, state.jobs.transcribe && state.jobs.transcribe.running,
    state.claude_paused_until, S.locale, showAll, [...read].length, new Date().getDate(), currentTab(state), state.categories]);
  if (sig === listSig) return;
  listSig = sig;
  const box = $("list");
  if (!state.items.length) { box.replaceChildren(el("p", { class: "empty" }, S.emptyList)); return; }
  const g = groupsOf(state);
  const head = (title, n, extra) => el("div", { class: "grp" }, title, el("span", { class: "count" }, String(n)), extra || null);
  const out = [];
  let firstHead = true;
  const keys = () => { if (!firstHead) return null; firstHead = false; return el("span", { class: "keys" }, el("kbd", {}, "j"), el("kbd", {}, "k"), ` ${S.keys}`); };
  if (g.you.length) { out.push(head(S.gYou, g.you.length, keys())); out.push(...g.you.map((i) => row(i, state, i.issue === sel, false))); }
  if (g.reports.length) {
    out.push(head(S.gReports, g.reports.length, keys()));
    if (state.categories) out.push(categoryTabs(state, g.reports, read));
    const reports = visibleReports(state, g.reports);
    const shown = showAll ? reports : reports.slice(0, LIST_LIMIT);
    out.push(...shown.map((i) => row(i, state, i.issue === sel, !read.has(i.issue))));
    if (!reports.length) out.push(el("p", { class: "empty" }, S.catEmpty));
    if (shown.length < reports.length) out.push(el("button", { class: "more", type: "button", onclick: () => { showAll = true; renderList(current); } }, S.showAll(reports.length)));
  }
  if (g.working.length) { out.push(head(S.gWorking, g.working.length, keys())); out.push(...g.working.map((i) => row(i, state, i.issue === sel, false))); }
  if (g.archive.length) { out.push(head(S.gArchive, g.archive.length, keys())); out.push(...g.archive.map((i) => row(i, state, i.issue === sel, false))); }
  box.replaceChildren(...out);
  const selRow = box.querySelector(".it.sel");
  if (selRow) selRow.scrollIntoView({ block: "nearest" });
}

// the reel card: its steps read like a pull request's checks

function stepWhy(name, st, item, state) {
  if (st.status === "done") {
    if (name === "download") return S.wDownload(clipDuration(st.duration), st.parts, st.author);
    if (name === "vision") return [el("span", { class: "nw" }, st.model || "Gemini"), st.frames ? `, ${S.wFrames(st.frames)}` : ""];
    if (name === "transcribe") return S.wSource[st.source] || "";
    if (name === "report") return [el("span", { class: "nw" }, st.model || "Claude"), `, ${S.wSearches(st.web_calls || 0)}`];
    if (name === "publish") return S.wPublish;
  }
  if (st.status === "skipped" && name === "vision") {
    if (st.reason === "over_threshold") return S.wVisionLong(Math.round(state.vision_max_s / 60));
    return st.reason === "unknown_duration" ? S.wVisionUnknown : S.wVisionError;
  }
  if (st.status === "waiting") {
    if (name === "transcribe") return S.wWhisper;
    if (name === "vision") return S.wGemini;
    if (name === "report") return S.wClaude(claudeWhen(state));
  }
  if (st.status === "failed") return S.wAttempt(st.attempts, state.max_attempts);
  return S.stepState[st.status] || "";
}

function checkRow(name, item, state) {
  const st = item.steps[name];
  const kind = stepDot(name, item, state);
  const showError = st.error && (st.status === "failed" || st.status === "skipped");
  const more = [];
  if (showError) {
    more.push(el("p", {}, explainError(st.error)));
    more.push(el("details", { class: "tech", "data-key": `err-${item.issue}-${name}` }, el("summary", {}, icon("chevron"), S.tech), el("pre", { class: "log" }, st.error)));
  }
  if (name === "report" && st.status === "done" && st.guard_blocked) more.push(el("p", {}, S.wGuard(st.guard_blocked)));
  return el("div", { class: "chk" },
    el("div", { class: "chk-row" }, dot(kind, S.stepState[st.status] || st.status),
      el("span", {}, el("b", {}, stepName(name)), el("span", { class: "why" }, stepWhy(name, st, item, state))),
      st.seconds ? nums(spent(st.seconds), "t") : el("span")),
    more.length ? el("div", { class: `chk-more${showError && item.status === "active" ? " warn" : ""}` }, more) : null);
}

function renderReel(item, state) {
  if (!item) return el("div", { class: "pane" }, backToList(), el("p", {}, S.notFound));
  const info = itemState(item, state);
  const dl = item.steps.download;
  const facts = el("div", { class: "facts" },
    categorySelect(item, state),
    labelPill(item.label),
    item.platform ? el("span", {}, S.platforms[item.platform] || item.platform) : null,
    dl.author ? el("span", {}, `@${dl.author}`) : null,
    dl.duration ? el("span", { class: "mono" }, clipDuration(dl.duration)) : null,
    item.created ? el("span", {}, dateText(item.created)) : null,
    item.issue_url ? el("a", { href: item.issue_url }, el("span", { class: "mono" }, `#${item.issue}`), icon("external")) : el("span", { class: "mono" }, `#${item.issue}`),
    item.source_url ? el("a", { href: item.source_url }, S.sourceVideo, icon("external")) : null);
  const total = STEP_ORDER.reduce((sum, name) => sum + (item.steps[name].seconds || 0), 0);
  let action = null;
  if (info.whisper) action = transcribeButton(item, state, "sm btn-go");
  else if (info.retry) action = retryButton(item, info.group === "you" ? "sm btn-go" : "sm");
  else if (info.duplicate) action = linkButton(S.openOther(item.duplicate_of), `#reel=${item.duplicate_of}`, { kind: "sm" });
  const right = info.next && state.next_runs.collect ? nums(S.next(shortWhen(state.next_runs.collect)), "muted")
    : (item.status === "done" && total ? nums(spent(total), "muted") : null);
  const done = item.status === "done";
  // all green: the checks fold to their header, like a merge box, and open on request
  const allGreen = done && STEP_ORDER.every((name) => ["done", "skipped"].includes(item.steps[name].status) && !(item.steps[name].error && item.steps[name].status === "skipped"));
  const folded = allGreen && !openSteps.has(item.issue);
  const toggle = allGreen ? button(folded ? S.showSteps : S.hideSteps, () => {
    if (openSteps.has(item.issue)) openSteps.delete(item.issue); else openSteps.add(item.issue);
    renderDetail(current, true);
  }, { kind: "sm link" }) : null;
  if (toggle) toggle.setAttribute("aria-expanded", String(!folded));
  const box = el("div", { class: `box${folded ? " folded" : ""}` },
    el("div", { class: `box-hd ${info.tone}` }, dot(info.dot), el("strong", {}, info.head), right, toggle, action),
    info.note ? el("p", { class: "box-note" }, info.note) : null,
    folded ? null : STEP_ORDER.map((name) => checkRow(name, item, state)));
  return el("div", { class: "pane" },
    wide() ? null : backToList(),
    el("div", { class: "head" }, coverNode(item, true),
      el("div", {}, el("h2", { tabindex: "-1", id: "detail-title" }, itemTitle(item)), facts)),
    box,
    done && item.verdict ? el("p", { class: "verdict" }, item.verdict) : null,
    done && item.report_url ? el("div", { class: "actions" },
      linkButton(S.readReport, `#report=${item.issue}`, { kind: "btn-go", iconName: "doc" }),
      githubButton(item.report_url, "")) : null);
}

function githubButton(url, kind) {
  const link = linkButton(S.openGithub, url, { kind, iconName: "external" });
  link.title = S.githubHint;
  return link;
}

function backToList() {
  return el("a", { class: "back", href: "#" }, icon("back"), S.backList);
}

// report reader: report.md from the local vault clone, built as DOM nodes (never as HTML)

async function loadReport(issue) {
  try {
    reports.set(issue, await api(`/api/report?issue=${issue}`));
  } catch (err) {
    reports.set(issue, { error: err.status === 404 ? S.reportMissing : err.message });
  }
  if (current && route().issue === issue) renderDetail(current, true);
}

function renderReport(issue, item) {
  const top = (github) => el("div", { class: "report-top" },
    el("a", { class: "back", href: `#reel=${issue}` }, icon("back"), S.backReel(issue)),
    github ? githubButton(github, "sm") : null);
  const data = reports.get(issue);
  if (!data) {
    loadReport(issue);
    return el("div", { class: "pane" }, top(item && item.report_url), el("p", { class: "muted" }, S.reportLoading));
  }
  markRead(issue);
  const github = data.github_url || (item && item.report_url);
  if (data.error) return el("div", { class: "pane" }, top(github), el("p", {}, data.error));
  return el("div", { class: "pane" }, top(github),
    data.truncated ? el("p", { class: "hint" }, S.reportTruncated) : null,
    el("article", { class: "prose" }, renderMarkdown(data.markdown)));
}

const LIST_RE = /^(\s*)([-*+]|\d{1,3}[.)])\s+(.*)$/;
const INLINE_RE = /`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<>()]*[^\s<>().,;:!?'"])|(?<![\w*])\*(?!\s)([^*]+?)\*(?![\w*])|(?<![\w_])_(?!\s)([^_]+?)_(?![\w_])/g;

function webLink(url, ...children) {
  const a = document.createElement("a");
  if (/^https?:\/\//.test(url)) { a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; }
  a.append(...children);
  return a;
}

function inline(text) {
  const out = [];
  let last = 0;
  for (const m of text.matchAll(INLINE_RE)) {
    if (m.index > last) out.push(text.slice(last, m.index));
    if (m[1] !== undefined) out.push(el("code", {}, m[1]));
    else if (m[2] !== undefined) out.push(el("strong", {}, inline(m[2])));
    else if (m[3] !== undefined) out.push(webLink(m[4], ...inline(m[3])));
    else if (m[5] !== undefined) out.push(webLink(m[5], m[5]));
    else out.push(el("em", {}, inline(m[6] !== undefined ? m[6] : m[7])));
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

function paragraphLines(lines) {
  const nodes = [];
  lines.forEach((line, i) => {
    const hard = / {2,}$|\\$/.test(line);
    nodes.push(...inline(line.replace(/ {2,}$|\\$/, "").trim()));
    if (i < lines.length - 1) nodes.push(hard ? el("br") : " ");
  });
  return nodes;
}

function isBlockStart(line) {
  return /^\s*(#{1,6}\s|```|>|(-{3,}|\*{3,}|_{3,})\s*$)/.test(line) || LIST_RE.test(line);
}

function parseList(lines, start) {
  const first = lines[start].match(LIST_RE);
  const indent = first[1].length;
  const ordered = /\d/.test(first[2]);
  const list = el(ordered ? "ol" : "ul");
  let li = null;
  let i = start;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      const next = lines.slice(i + 1).find((l) => l.trim());
      const nm = next && next.match(LIST_RE);
      if (nm && nm[1].length >= indent) { i += 1; continue; }
      break;
    }
    const m = line.match(LIST_RE);
    const lineIndent = line.match(/^\s*/)[0].length;
    if (m && lineIndent > indent + 1 && li) {
      const [sub, next] = parseList(lines, i);
      li.append(sub);
      i = next;
      continue;
    }
    if (m && lineIndent <= indent + 1 && lineIndent >= indent) {
      if (/\d/.test(m[2]) !== ordered) break;
      li = el("li", {}, inline(m[3]));
      if (ordered) li.value = parseInt(m[2], 10);
      list.append(li);
      i += 1;
      continue;
    }
    if (!m && li && lineIndent > indent) {  // a wrapped line of the item above
      li.append(" ", ...inline(line.trim()));
      i += 1;
      continue;
    }
    break;
  }
  return [list, i];
}

function renderMarkdown(md) {
  const lines = String(md || "").replace(/\r/g, "").split("\n");
  const out = document.createDocumentFragment();
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i += 1; continue; }
    if (/^\s*```/.test(line)) {
      const body = [];
      i += 1;
      while (i < lines.length && !/^\s*```/.test(lines[i])) { body.push(lines[i]); i += 1; }
      out.append(el("pre", { class: "code" }, el("code", {}, body.join("\n"))));
      i += 1;
      continue;
    }
    const h = line.match(/^(#{1,6})\s+(.*?)\s*#*\s*$/);
    if (h) {
      out.append(el(`h${Math.min(h[1].length + 1, 6)}`, {}, inline(h[2])));
      i += 1;
      continue;
    }
    if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) { out.append(el("hr")); i += 1; continue; }
    if (/^\s*>/.test(line)) {
      const body = [];
      while (i < lines.length && /^\s*>/.test(lines[i])) { body.push(lines[i].replace(/^\s*>\s?/, "")); i += 1; }
      out.append(el("blockquote", {}, renderMarkdown(body.join("\n"))));
      continue;
    }
    if (LIST_RE.test(line)) {
      const [list, next] = parseList(lines, i);
      out.append(list);
      i = next;
      continue;
    }
    if (/^\s*\|/.test(line) && i + 1 < lines.length && /^\s*\|?\s*:?-{3,}/.test(lines[i + 1])) {
      const cells = (r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const table = el("table", {}, el("thead", {}, el("tr", {}, cells(line).map((c) => el("th", {}, inline(c))))));
      const tbody = el("tbody");
      i += 2;
      while (i < lines.length && /^\s*\|/.test(lines[i])) { tbody.append(el("tr", {}, cells(lines[i]).map((c) => el("td", {}, inline(c))))); i += 1; }
      table.append(tbody);
      out.append(el("div", { class: "table-wrap" }, table));
      continue;
    }
    const para = [];
    while (i < lines.length && lines[i].trim() && !(para.length && isBlockStart(lines[i]))) { para.push(lines[i]); i += 1; }
    out.append(el("p", {}, paragraphLines(para)));
  }
  return out;
}

// system: services, schedule, recent activity

function sysRow(kind, name, text, actions = []) {
  return el("div", { class: "sys-row" }, dot(kind), el("span", {}, el("b", {}, name), el("span", {}, text)),
    actions.length ? el("span", { class: "actions" }, actions) : el("span"));
}

function servicesBox(state) {
  const rows = [];
  rows.push(sysRow(state.paused ? "pending" : "done", S.autoName,
    state.paused ? S.autoOff : S.autoOn(Boolean(state.next_runs.collect)),
    [button(state.paused ? S.resume : S.pause, () => act({ action: state.paused ? "resume" : "pause" }),
      { kind: "sm", iconName: state.paused ? "play" : "pause" })]));
  const paused = state.gemini_models.filter((g) => g.paused_until);
  const ready = state.gemini_models.filter((g) => !g.paused_until);
  let gText;
  if (!paused.length) gText = S.geminiOk(state.gemini_models[0].model);
  else if (ready.length) gText = S.geminiSome(paused.map((g) => S.until(g.model, whenText(g.paused_until))).join(", "));
  else gText = S.geminiAll(whenText(Math.min(...paused.map((g) => g.paused_until))));
  rows.push(sysRow(paused.length ? "waiting" : "done", S.geminiName, gText,
    paused.length ? [button(S.resumeNow, () => act({ action: "resume_gemini" }), { kind: "sm" })] : []));
  rows.push(state.claude_paused_until
    ? sysRow("waiting", S.claudeName, S.claudePaused(whenText(state.claude_paused_until)),
      [button(S.resumeNow, () => act({ action: "resume_claude" }), { kind: "sm" })])
    : sysRow("done", S.claudeName, `${S.claudeOk} ${S.claudeAccount(state.claude_account)}`));
  const trIssue = state.transcribing[0] || (state.jobs.transcribe && state.jobs.transcribe.running ? state.jobs.transcribe.issue : null);
  if (transcribeBusy(state)) rows.push(sysRow("running", S.whisperName, S.whisperRunning(trIssue)));
  else if (state.whisper_queue) rows.push(sysRow("you", S.whisperName, S.whisperQueue(state.whisper_queue)));
  else rows.push(sysRow("done", S.whisperName, S.whisperNone));
  const yt = state.ytdlp;
  const old = yt.age_days !== null && yt.age_days > 30;
  rows.push(sysRow(old ? "waiting" : "done", S.ytName, old ? S.ytOld(yt.version, yt.age_days) : S.ytOk(yt.version, yt.age_days)));
  const on = notificationsOn();
  const denied = on && "Notification" in window && Notification.permission !== "granted";
  rows.push(sysRow(on ? "done" : "pending", S.notifyName, on ? (denied ? S.notifyDenied : S.notifyOn) : S.notifyOff,
    on ? [button(S.test, () => notify("lazareel", S.testBody), { kind: "sm" })]
      : [button(S.enable, enableNotifications, { kind: "sm", iconName: "bell" })]));
  return el("div", { class: "box" }, el("div", { class: "box-hd" }, el("strong", {}, S.services)), rows);
}

function parseFriendly(schedule) {
  const out = { range: null, extra: [], whisper: null };
  for (const expr of schedule.collect) {
    let m = expr.match(/^0 (\d+)-(\d+) \* \* \*$/);
    if (m && !out.range) { out.range = [Number(m[1]), Number(m[2])]; continue; }
    m = expr.match(/^0 (\d+) \* \* \*$/);
    if (m) { out.extra.push(Number(m[1])); continue; }
    if (expr === "0 * * * *" && !out.range) { out.range = [0, 23]; continue; }
    return null;
  }
  if (schedule.transcribe.length > 1) return null;
  if (schedule.transcribe.length) {
    const m = schedule.transcribe[0].match(/^(\d+) (\d+) \* \* \*$/);
    if (!m) return null;
    out.whisper = [Number(m[2]), Number(m[1])];
  }
  return out;
}

function describeCollect(exprs) {
  if (!exprs.length) return S.never;
  const f = parseFriendly({ collect: exprs, transcribe: [] });
  if (!f) return `${S.custom} (${exprs.join("; ")})`;
  const parts = [];
  if (f.range) parts.push(S.everyHour(f.range[0], f.range[1]));
  if (f.extra.length) parts.push(S.atHours(f.extra));
  return parts.join(f.extra.length > 1 ? ", " : S.and);
}

function describeTranscribe(exprs) {
  if (!exprs.length) return S.never;
  const f = parseFriendly({ collect: [], transcribe: exprs });
  if (!f) return `${S.custom} (${exprs.join("; ")})`;
  return S.daily(`${pad(f.whisper[0])}:${pad(f.whisper[1])}`);
}

function scheduleBox(state) {
  const box = el("div", { class: "box", id: "schedule" });
  if (editorOpen) { box.append(...editorNodes(state)); return box; }
  const line = (kind, name, exprs, describe, next) => el("div", { class: "sys-row" }, dot(kind),
    el("span", {}, el("b", {}, name), el("span", {}, capitalize(describe(exprs)) + ".")),
    next ? nums(S.nextAt(shortWhen(next)), "muted") : el("span"));
  box.append(
    el("div", { class: "box-hd" }, el("strong", {}, S.schedTitle),
      el("span", { class: "hint" }, state.schedule_source === "panel" ? S.sourcePanel : S.sourceConfig),
      state.schedule_source === "panel" ? button(S.resetCfg, () => act({ action: "schedule_reset" }), { kind: "sm" }) : null,
      button(S.change, () => { editorOpen = true; renderDetail(current || state, true); }, { kind: "sm" })),
    line(state.schedule.collect.length ? "done" : "pending", S.schedCollect, state.schedule.collect, describeCollect, state.next_runs.collect),
    line(state.schedule.transcribe.length ? "done" : "pending", S.schedTranscribe, state.schedule.transcribe, describeTranscribe, state.next_runs.transcribe));
  return box;
}

function editorNodes(state) {
  const f = parseFriendly(state.schedule);
  const hours = (selected) => Array.from({ length: 24 }, (_, h) => el("option", { value: String(h), selected: h === selected }, String(h)));
  const hourly = el("input", { type: "checkbox", id: "f-hourly" });
  hourly.checked = Boolean(f ? f.range : true);
  const from = el("select", { id: "f-from", "aria-label": S.hourlyFrom }, hours(f && f.range ? f.range[0] : 8));
  const to = el("select", { id: "f-to", "aria-label": S.to }, hours(f && f.range ? f.range[1] : 23));
  const extra = el("input", { type: "text", id: "f-extra", inputmode: "numeric", value: f ? f.extra.join(", ") : "" });
  const nightly = el("input", { type: "checkbox", id: "f-nightly" });
  nightly.checked = Boolean(f && f.whisper);
  const at = el("input", { type: "time", id: "f-at", value: f && f.whisper ? `${pad(f.whisper[0])}:${pad(f.whisper[1])}` : "02:00" });
  const cronCollect = el("textarea", { id: "f-cron-collect", rows: "3", spellcheck: "false" });
  const cronTranscribe = el("textarea", { id: "f-cron-transcribe", rows: "2", spellcheck: "false" });
  cronCollect.value = state.schedule.collect.join("\n");
  cronTranscribe.value = state.schedule.transcribe.join("\n");
  const friendly = el("div", { class: "editor" },
    el("fieldset", {}, el("legend", {}, S.schedCollect),
      el("div", { class: "field" }, hourly, el("label", { for: "f-hourly" }, S.hourlyFrom), from, el("span", {}, S.to), to),
      el("div", { class: "field" }, el("label", { for: "f-extra" }, S.extra), extra),
      el("p", { class: "hint" }, S.extraHint)),
    el("fieldset", {}, el("legend", {}, S.schedTranscribe),
      el("div", { class: "field" }, nightly, el("label", { for: "f-nightly" }, S.dailyAt), at)));
  const advanced = el("details", { class: "tech editor" }, el("summary", {}, icon("chevron"), S.advanced),
    el("p", { class: "hint" }, S.cronHint),
    el("label", { for: "f-cron-collect" }, S.schedCollect), cronCollect,
    el("label", { for: "f-cron-transcribe" }, S.schedTranscribe), cronTranscribe);
  if (!f) { advanced.open = true; friendly.hidden = true; }
  advanced.addEventListener("toggle", () => { if (f) friendly.hidden = advanced.open; });
  const error = el("p", { class: "form-error", role: "alert", hidden: true });

  function build() {
    const lines = (box) => box.value.split("\n").map((l) => l.trim()).filter(Boolean);
    if (advanced.open) return { collect: lines(cronCollect), transcribe: lines(cronTranscribe) };
    const collect = [];
    if (hourly.checked) {
      const a = Number(from.value), b = Number(to.value);
      if (a > b) throw new Error(S.errRange);
      collect.push(a === b ? `0 ${a} * * *` : `0 ${a}-${b} * * *`);
    }
    const singles = extra.value.split(/[,\s]+/).filter(Boolean).map(Number);
    if (singles.some((h) => !Number.isInteger(h) || h < 0 || h > 23)) throw new Error(S.errHours);
    for (const h of [...new Set(singles)]) collect.push(`0 ${h} * * *`);
    const transcribe = [];
    if (nightly.checked) {
      const m = at.value.match(/^(\d{1,2}):(\d{2})/);
      if (!m) throw new Error(S.errTime);
      transcribe.push(`${Number(m[2])} ${Number(m[1])} * * *`);
    }
    return { collect, transcribe };
  }

  async function save() {
    let schedule;
    try {
      schedule = build();
    } catch (err) {
      error.textContent = err.message;
      error.hidden = false;
      return;
    }
    error.hidden = true;
    editorOpen = false;
    if (!(await act({ action: "schedule", schedule }))) editorOpen = true;
    if (current) renderDetail(current, true);
  }

  setTimeout(() => (f ? from : cronCollect).focus(), 0);
  return [
    el("div", { class: "box-hd" }, el("strong", {}, S.schedTitle)),
    f ? null : el("p", { class: "box-note" }, S.customNote),
    friendly, advanced,
    el("div", { class: "editor" }, error, el("div", { class: "actions" },
      button(S.save, save, { kind: "sm btn-go" }),
      button(S.cancel, () => { editorOpen = false; renderDetail(current || state, true); }, { kind: "sm" }))),
  ].filter(Boolean);
}

function eventRow(ev) {
  const known = current && ev.issue && current.items.some((i) => i.issue === ev.issue);
  return el("div", { class: `ev${ev.fresh ? " new" : ""}` }, el("time", {}, nums(capitalize(whenText(ev.ts)))), el("span", {}, ev.message),
    known ? el("a", { href: `#reel=${ev.issue}`, class: "mono" }, S.openReel(ev.issue)) : el("span"));
}

function renderSystem(state) {
  return el("div", { class: "pane" },
    wide() ? null : backToList(),
    el("div", { class: "head" }, el("div", {}, el("h2", { tabindex: "-1", id: "detail-title" }, S.sysTitle))),
    servicesBox(state),
    scheduleBox(state),
    el("div", { class: "box" }, el("div", { class: "box-hd" }, el("strong", {}, S.actTitle)),
      events.length ? events.slice(0, 40).map(eventRow) : el("p", { class: "box-note" }, S.noEvents)));
}

function renderWelcome() {
  return el("div", { class: "welcome" }, el("h2", {}, S.welcomeTitle), el("ol", {}, S.welcomeSteps.map((s) => el("li", {}, s))));
}

function renderDetail(state, force = false) {
  const r = route();
  document.body.classList.toggle("route-list", r.kind === "list");
  const issue = selectedIssue(state);
  const item = issue === null ? null : state.items.find((i) => i.issue === issue);
  let sig;
  if (r.kind === "report") sig = JSON.stringify([r, item && item.report_url, S.locale, reports.has(r.issue)]);
  else if (r.kind === "system") sig = JSON.stringify([r, state.paused, state.gemini_models, state.claude_paused_until, state.transcribing,
    state.jobs.transcribe && state.jobs.transcribe.running, state.whisper_queue, state.schedule, state.schedule_source,
    state.next_runs, state.ytdlp, events.length && events[0].id, S.locale, notificationsOn()]);
  else sig = JSON.stringify([r, issue, item, state.transcribing, state.jobs.transcribe && state.jobs.transcribe.running,
    state.claude_paused_until, state.next_runs.collect, S.locale, new Date().getDate(), state.categories]);
  if (!force && (sig === detailSig || (r.kind === "system" && editorOpen))) return;
  detailSig = sig;
  const open = new Set([...document.querySelectorAll("#detail details[open]")].map((d) => d.dataset.key));
  let node;
  if (r.kind === "report") node = renderReport(r.issue, item);
  else if (r.kind === "system") node = renderSystem(state);
  else if (issue === null) node = state.items.length ? el("div") : renderWelcome();
  else node = renderReel(item, state);
  $("detail").replaceChildren(node);
  for (const d of document.querySelectorAll("#detail details[data-key]")) if (open.has(d.dataset.key)) d.open = true;
}

// top bar, job strip, activity strip

function health(state) {
  if (state.paused) return { kind: "pending", cls: "off", text: S.hPaused };
  if (state.claude_paused_until) return { kind: "waiting", cls: "warn", text: S.hClaude(whenText(state.claude_paused_until)) };
  const paused = state.gemini_models.filter((g) => g.paused_until);
  if (paused.length && paused.length === state.gemini_models.length) return { kind: "waiting", cls: "warn", text: S.hGemini(whenText(Math.min(...paused.map((g) => g.paused_until)))) };
  if (state.ytdlp.age_days !== null && state.ytdlp.age_days > 30) return { kind: "waiting", cls: "warn", text: S.hYt };
  return { kind: "done", cls: "", text: S.hOk };
}

function renderTop(state) {
  const h = health(state);
  const pill = $("health");
  pill.className = `health ${h.cls}`.trim();
  pill.title = S.hTitle;
  pill.replaceChildren(dot(h.kind), h.text);
  $("next").replaceChildren(state.paused ? "" : (state.next_runs.collect ? nums(S.next(shortWhen(state.next_runs.collect))) : S.noNext));
  const running = Boolean(state.jobs.collect && state.jobs.collect.running);
  const collect = $("collect");
  collect.replaceChildren(icon("sync"), running ? S.collectRunning : S.collect);
  collect.disabled = running;
  collect.title = S.collectHelp;
}

function jobRow(job) {
  const w = whenText(job.started);
  const isCollect = job.name === "collect";
  let text, kind;
  if (job.running) { text = isCollect ? S.jobCollectRun(w) : S.jobTrRun(job.issue, w); kind = "running"; }
  else if (job.exit_code === 0) { text = isCollect ? S.jobCollectOk(w) : S.jobTrOk(job.issue); kind = "done"; }
  else { text = isCollect ? S.jobCollectErr(w) : S.jobTrErr(job.issue); kind = "failed"; }
  const key = `${job.name}-${job.started}`;
  const wrap = el("div", {}, el("div", { class: "run" }, dot(kind), el("span", { class: "text" }, text),
    button(openLog === job.name ? S.hideLog : S.showLog, () => toggleLog(job.name), { kind: "sm" }),
    job.running ? null : button(S.dismiss, () => {
      dismissed.add(key);
      if (openLog === job.name) openLog = "";
      if (current) renderJob(current);
    }, { kind: "sm" })));
  if (openLog === job.name) wrap.append(el("pre", { class: "log", id: `log-${job.name}` }));
  return wrap;
}

function renderJob(state) {
  const box = $("job");
  const jobs = Object.values(state.jobs)
    .filter((j) => j.running || (state.now - j.started < 3600 && !dismissed.has(`${j.name}-${j.started}`)))
    .sort((a, b) => b.started - a.started);
  const rows = jobs.map(jobRow);
  const panelTranscribing = state.jobs.transcribe && state.jobs.transcribe.running;
  if (!panelTranscribing && state.transcribing.length) {
    rows.push(el("div", { class: "run" }, dot("running"), el("span", { class: "text" }, S.cronTr(state.transcribing[0]))));
  }
  box.replaceChildren(...rows);
  box.hidden = rows.length === 0;
  if (openLog && jobs.some((j) => j.name === openLog)) loadLog(openLog);
  layoutStrips();
}

function toggleLog(name) {
  openLog = openLog === name ? "" : name;
  if (current) renderJob(current);
}

async function loadLog(name) {
  try {
    const data = await api(`/api/log?job=${encodeURIComponent(name)}`);
    const pre = $(`log-${name}`);
    if (!pre) return;
    pre.textContent = data.log || "";
    pre.scrollTop = pre.scrollHeight;
  } catch (err) {
    showBanner(err.message);
  }
}

function renderActivity(state) {
  const days = 60;
  const today = dayStart(new Date());
  const counts = new Array(days).fill(0);
  for (const item of state.items) {
    const t = Date.parse(item.created || "");
    if (Number.isNaN(t)) continue;
    const back = Math.round((today - dayStart(new Date(t))) / 86400000);
    if (back >= 0 && back < days) counts[days - 1 - back] += 1;
  }
  const cells = el("span", { class: "cells", role: "img", "aria-label": S.activity });
  counts.forEach((n, i) => {
    const d = new Date(today - (days - 1 - i) * 86400000);
    const label = S.dayCount(d.toLocaleDateString(S.locale, { day: "numeric", month: "short" }), n);
    cells.append(el("i", { class: n ? `l${Math.min(n, 4)}` : "", title: label }));
  });
  const done = state.items.filter((i) => i.status === "done").length;
  $("activity").replaceChildren(el("span", { class: "label" }, S.activity), cells, nums(S.totals(state.items.length, done), "total"));
}

// the panes fill the window under the header and the strips
function layoutStrips() {
  const top = document.querySelector(".top").offsetHeight + $("banner").offsetHeight + $("job").offsetHeight + $("activity").offsetHeight;
  document.documentElement.style.setProperty("--strips", `${top - document.querySelector(".top").offsetHeight}px`);
}

// keyboard: j and k move through the reels, Escape goes back

function onKey(event) {
  if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(event.target.tagName)) return;
  const r = route();
  if (event.key === "Escape") {
    if (r.kind === "report") location.hash = `#reel=${r.issue}`;
    else if (r.kind !== "list") location.hash = "#";
    return;
  }
  if (!["j", "k", "ArrowDown", "ArrowUp"].includes(event.key) || !current) return;
  if (event.key.startsWith("Arrow") && !event.target.closest(".list")) return;
  const links = [...document.querySelectorAll("#list a.stretch")];
  if (!links.length) return;
  const sel = selectedIssue(current);
  const at = links.findIndex((a) => a.getAttribute("href") === `#reel=${sel}`);
  const step = event.key === "j" || event.key === "ArrowDown" ? 1 : -1;
  const next = links[Math.max(0, Math.min(links.length - 1, at + step))];
  event.preventDefault();
  location.hash = next.getAttribute("href");
  next.focus({ preventScroll: true });
}

// loop

async function refresh() {
  const state = await api("/api/state");
  if (STRINGS[state.lang] && S !== STRINGS[state.lang]) {
    S = STRINGS[state.lang];
    document.documentElement.lang = state.lang;
    listSig = ""; detailSig = "";
  }
  current = state;
  initReadMarks(state);
  renderTop(state);
  renderJob(state);
  renderActivity(state);
  renderList(state);
  renderDetail(state);
  layoutStrips();
  showBanner("");
  return state;
}

async function pollEvents() {
  const fresh = await api(`/api/events?after=${lastEventId}`);
  for (const ev of fresh) {
    lastEventId = Math.max(lastEventId, ev.id);
    events.unshift({ ...ev, fresh: true });
    notify("lazareel", ev.message);
  }
  events = events.slice(0, 60);
  return fresh.length > 0;
}

let ticks = 0;
async function tick() {
  ticks += 1;
  try {
    const fresh = await pollEvents();
    const busy = current && (Object.values(current.jobs).some((j) => j.running) || current.transcribing.length > 0);
    if (fresh || busy || ticks % 4 === 0) await refresh();
  } catch (err) {
    showBanner(err.message);
  }
}

async function start() {
  readHash();
  $("collect").addEventListener("click", () => act({ action: "collect" }));
  document.addEventListener("keydown", onKey);
  window.addEventListener("hashchange", () => {
    if (!current) return;
    renderList(current);
    renderDetail(current, true);
    $("detail").scrollTop = 0;
    if (!wide()) window.scrollTo(0, 0);
    const heading = $("detail-title");
    if (heading && route().kind !== "list") heading.focus({ preventScroll: true });
  });
  window.addEventListener("resize", () => { if (current) { listSig = ""; renderList(current); renderDetail(current); layoutStrips(); } });
  try {
    const state = await refresh();
    lastEventId = state.last_event_id;  // the first load does not replay old events as notifications
    const recent = await api(`/api/events?after=${Math.max(0, lastEventId - 40)}`);
    events = recent.reverse();
    if (route().kind === "system") renderDetail(state, true);
  } catch (err) {
    showBanner(err.message);
  }
  setInterval(tick, 5000);
}

start();
