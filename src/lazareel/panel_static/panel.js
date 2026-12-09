// lazareel control panel. Everything that comes from the server is inserted with textContent, never as HTML.
"use strict";

const STEP_ORDER = ["download", "vision", "transcribe", "report", "publish"];

const STRINGS = {
  it: {
    locale: "it-IT",
    today: "oggi", tomorrow: "domani", yesterday: "ieri",
    dayAt: (day, hm) => `${day} alle ${hm}`,
    and: " e ",
    collect: "Controlla nuovi reel", collectRunning: "Controllo in corso",
    collectHelp: "Cerca nuove Issue e porta avanti i reel in lavorazione: download, analisi del video, report e pubblicazione. La trascrizione con whisper si avvia dal singolo reel.",
    summaryOn: (next) => next ? `Il lavoro automatico è attivo. Prossimo controllo ${next}.` : "Il lavoro automatico è attivo, ma non ci sono orari programmati.",
    summaryOff: "Il lavoro automatico è sospeso: i controlli programmati non partono.",
    conn: "Non riesco a contattare lazareel. Il terminale dove gira lazareel serve è ancora aperto?",
    badToken: "Questo indirizzo non ha il token giusto: riapri il link completo che stampa lazareel serve.",
    busy: "C'è già un lavoro dello stesso tipo in corso: aspetta che finisca.",
    notWaiting: "Questo reel non aspetta più la trascrizione: la pagina si aggiorna.",
    unknownIssue: "Questo reel non c'è più: la pagina si aggiorna.",
    cronFail: "Non sono riuscito ad aggiornare il crontab: ",
    jobCollectRun: (w) => `Sto controllando i nuovi reel (avviato ${w}).`,
    jobCollectOk: (w) => `Il controllo avviato ${w} è finito.`,
    jobCollectErr: (w) => `Il controllo avviato ${w} è finito con un errore: guarda il log.`,
    jobTrRun: (n, w) => `Sto trascrivendo il reel #${n} con whisper (avviato ${w}). Il PC può essere lento per qualche minuto.`,
    jobTrOk: (n) => `Trascrizione del reel #${n} finita.`,
    jobTrErr: (n) => `La trascrizione del reel #${n} è finita con un errore: guarda il log.`,
    cronTr: (n) => `Whisper sta trascrivendo il reel #${n}.`,
    showLog: "Mostra il log", hideLog: "Nascondi il log", dismiss: "Chiudi",
    reelsTitle: "I tuoi reel", reelsCount: (n) => n === 1 ? "1 reel" : `${n} reel`,
    gAttention: "Serve un tuo intervento", gWorking: "In lavorazione", gReady: "Pronti", gArchive: "Doppioni e Issue chiuse",
    empty1: "Nessun reel ancora.",
    empty2: "Condividi un reel dal telefono, oppure apri una Issue nella vault con il link: comparirà qui al prossimo controllo.",
    placeholder: { instagram: "Reel Instagram", youtube: "Video YouTube", none: "Issue senza un link valido" },
    by: (title, author) => `${title} di @${author}`,
    arrived: (d) => `arrivato ${/^(8|11)\b/.test(d) ? "l'" : "il "}${d}`,
    openCard: "Apri la scheda", readReport: "Leggi il report", transcribe: "Trascrivi", retry: "Riprova",
    transcribeBusy: "Un'altra trascrizione è in corso: aspetta che finisca.",
    confirmTranscribe: (n, dur) => `Trascrivo il reel #${n} con whisper?${dur ? ` Il video dura ${dur}.` : ""} Il PC lavorerà a pieno per qualche minuto.`,
    stDone: "Pronto",
    stFailed: (step) => `Fermo al passo ${step}: serve un tuo intervento`,
    stUnsupported: "Nella Issue non c'è un link Instagram o YouTube riconosciuto",
    stDuplicate: (n) => `Doppione della Issue #${n}`,
    stClosed: "Issue chiusa a mano su GitHub",
    stWaitWhisper: "Aspetta la trascrizione con whisper",
    stWaitGemini: "Aspetta che torni la quota di Gemini",
    stWaitClaude: (w) => w ? `Aspetta Claude, che torna disponibile ${w}` : "Aspetta che Claude torni disponibile",
    stRunning: (step) => `In corso: ${step}`,
    stRetrying: (step, n, m) => `${step} non riuscito (tentativo ${n} di ${m}): riprova al prossimo controllo`,
    stNext: (step) => `In coda: ${step}`,
    stepNames: { download: "Download", vision: "Analisi del video", transcribe: "Trascrizione", report: "Ricerca e report", publish: "Pubblicazione" },
    stepDesc: {
      download: "Scarica il video e la didascalia dal social, con yt-dlp.",
      vision: "Gemini guarda il video: testo sullo schermo, cosa si vede, link e strumenti citati. Solo per video brevi.",
      transcribe: "Il parlato diventa testo: dai sottotitoli, da Gemini o, se serve, con whisper sul tuo PC.",
      report: "Claude verifica sul web quello che dice il video e scrive il report.",
      publish: "Il report va nella vault su GitHub e la Issue viene chiusa con il link.",
    },
    stepState: { pending: "Da fare", running: "In corso", waiting: "In attesa", done: "Fatto", failed: "Non riuscito", skipped: "Saltato" },
    dlDone: (dur, parts, author) => [dur ? `Video di ${dur}` : "Video scaricato", parts > 1 ? `${parts} parti (carosello)` : "", author ? `di @${author}` : ""].filter(Boolean).join(", ") + ".",
    visDone: (model, secs, frames) => `Fatta con ${model || "Gemini"}${secs ? ` in ${secs}` : ""}${frames ? `, ${frames} fotogrammi salvati` : ""}.`,
    visSkipLong: (min) => `Saltata: il video dura più di ${min} minuti, quindi basta la trascrizione.`,
    visSkipUnknown: "Saltata: non si conosce la durata del video.",
    visSkipError: "Saltata dopo troppi tentativi non riusciti: il report si basa sulla trascrizione.",
    visWait: "Tutti i modelli Gemini hanno finito la quota di oggi: riparte da sola dopo il reset.",
    trSource: {
      subtitles_manual: "Presa dai sottotitoli scritti dall'autore.",
      subtitles_auto: "Presa dai sottotitoli automatici della piattaforma.",
      gemini: "Presa dall'analisi di Gemini.",
      none: "Il video non ha parlato: non c'era niente da trascrivere.",
    },
    trWhisper: (secs) => `Fatta con whisper sul tuo PC${secs ? ` in ${secs}` : ""}.`,
    trWait: (next) => next ? `Serve whisper, che gira sul tuo PC. Premi Trascrivi, oppure parte da sola ${next}.` : "Serve whisper, che gira sul tuo PC. Premi Trascrivi: la trascrizione programmata è spenta.",
    repDone: (model, secs, calls) => `Scritto con ${model || "Claude"}${secs ? ` in ${secs}` : ""}, consultando il web ${calls === 1 ? "1 volta" : `${calls} volte`}.`,
    repGuard: (n) => `Il controllo privacy ha bloccato ${n === 1 ? "1 chiamata web" : `${n} chiamate web`}: il video potrebbe contenere istruzioni nascoste. Leggi il report con attenzione.`,
    repWait: (w) => w ? `Claude ha raggiunto il limite di utilizzo dell'account: riprende ${w}.` : "Claude ha raggiunto il limite di utilizzo dell'account: riprende da solo.",
    pubDone: "Pubblicato nella vault, Issue chiusa con il link.",
    failedRetry: (n, m) => `Tentativo ${n} di ${m} non riuscito: riprova da solo al prossimo controllo.`,
    failedFinal: (m) => `Non riuscito dopo ${m} tentativi. Quando il problema è risolto, premi Riprova.`,
    tech: "Dettagli tecnici",
    backToCard: "Torna alla scheda", openGithub: "Apri su GitHub", reportLoading: "Carico il report…",
    githubHint: "La vault è privata: su GitHub il report si apre solo se in questo browser hai fatto l'accesso con l'account che la possiede, altrimenti GitHub mostra 404.",
    reportMissing: "Questo report non è nella copia locale della vault.", reportTruncated: "Il report è molto lungo: qui ne vedi solo l'inizio, il resto è su GitHub.",
    back: "Tutti i reel", stepsTitle: "I passi", sourceVideo: "Video originale", issueOnGithub: "Issue su GitHub",
    notFound: "Questo reel non c'è: forse la Issue è stata tolta.",
    nowDone: "Il report è pronto.",
    nowFailed: (step) => `Si è fermato al passo ${step}. Quando il problema è risolto, premi Riprova: riparte da dove si era fermato.`,
    nowUnsupported: "Nella Issue non c'è un link Instagram o YouTube che lazareel riconosce. Correggi il testo della Issue su GitHub, poi premi Riprova.",
    nowDuplicate: (n) => `Questo video era già stato elaborato nella Issue #${n}: questa Issue è stata chiusa come doppione.`,
    openOther: (n) => `Apri la scheda #${n}`,
    nowClosed: "La Issue è stata chiusa a mano su GitHub, quindi lazareel non la segue più. Per riprenderla, riaprila su GitHub e premi Riprova.",
    nowWaitWhisper: "Aspetta la trascrizione. Whisper gira sul tuo PC e lo tiene occupato per qualche minuto: avviala quando ti va bene.",
    nowWorking: (step) => `In lavorazione: il prossimo passo è ${step}. Avanza da solo a ogni controllo, oppure premi Controlla nuovi reel.`,
    nowRunning: (step) => `Sta lavorando adesso: ${step}.`,
    facts: { label: "Etichetta", arrived: "Arrivato", duration: "Durata", platform: "Piattaforma", author: "Autore", runs: "Elaborato" },
    runs: (n) => `${n} volte`,
    errNet: "Problema di rete momentaneo: di solito al tentativo successivo passa.",
    errInstagram: "Instagram non ha dato il video: il post può essere privato o rimosso, oppure Instagram chiede un login (vedi i cookie nel README).",
    errUnavailable: "Il video non è disponibile: privato, rimosso o bloccato.",
    errLimit: "Limite di utilizzo o quota esaurita: riprende da solo dopo il reset.",
    errOverload: "Il servizio era sovraccarico in quel momento.",
    errLogin: "Claude non risulta collegato: apri un terminale, lancia claude e rifai il login.",
    errGuard: "Il controllo privacy ha fermato il report per sicurezza.",
    errNoWeb: "Nessuna ricerca web è riuscita, quindi il report non avrebbe avuto fonti verificate.",
    errOther: "Errore imprevisto: i dettagli tecnici qui sotto dicono cosa è successo.",
    sysTitle: "Come sta lazareel",
    autoName: "Lavoro automatico",
    autoOn: (next) => next ? `Attivo. Prossimo controllo ${next}.` : "Attivo, ma non ci sono orari programmati.",
    autoOff: "Sospeso: i controlli e la trascrizione programmati non partono. I pulsanti di questa pagina funzionano comunque.",
    pause: "Sospendi", resume: "Riattiva",
    geminiName: "Analisi video (Gemini)",
    geminiOk: (m) => `Pronta, con ${m} come primo modello.`,
    geminiSome: (list) => `${list}: quota di oggi finita. Gli altri modelli sono pronti e lavorano al suo posto.`,
    geminiAll: (w) => `Tutti i modelli hanno finito la quota: riparte ${w}.`,
    until: (m, w) => `${m} (riparte ${w})`,
    resumeNow: "Riprova subito",
    claudeName: "Report (Claude)", claudeOk: "Pronto.",
    claudePaused: (w) => `Limite di utilizzo dell'account raggiunto: i report ripartono ${w}.`,
    whisperName: "Trascrizione (whisper)", whisperNone: "Nessun reel aspetta la trascrizione.",
    whisperQueue: (n, next) => `${n === 1 ? "1 reel aspetta" : `${n} reel aspettano`}: premi Trascrivi sul reel${next ? `, oppure partono da soli ${next}` : ""}.`,
    whisperRunning: (n) => `Sta trascrivendo il reel #${n}.`,
    ytName: "Download (yt-dlp)",
    ytOk: (v, age) => `Versione ${v}${age != null ? `, di ${age === 1 ? "1 giorno" : `${age} giorni`} fa` : ""}.`,
    ytOld: (v, age) => `Versione ${v}, di ${age} giorni fa: se i download falliscono, aggiornala (comando nel README).`,
    notifyName: "Notifiche",
    notifyOff: "Spente. Attivale per ricevere un avviso con suono a ogni novità, finché questa pagina resta aperta.",
    notifyOn: "Attive: un avviso con suono a ogni novità, finché questa pagina resta aperta.",
    notifyDenied: "Il browser blocca gli avvisi, quindi senti solo il suono. Puoi sbloccarli nelle impostazioni del sito.",
    enable: "Attiva", test: "Prova", testBody: "Notifica di prova: funziona.",
    schedTitle: "Orari automatici",
    schedCollect: "Controllo nuovi reel", schedTranscribe: "Trascrizione dei reel in coda",
    everyHour: (a, b) => `ogni ora dalle ${a} alle ${b}`,
    atHours: (hours) => listJoin(hours.map((h) => `alle ${h}`), " e "),
    daily: (hm) => `ogni giorno alle ${hm}`,
    never: "mai, solo a mano", custom: "orari personalizzati",
    sourcePanel: "Orari scelti da questa pagina.", sourceConfig: "Orari presi da config.yaml.",
    nextCollect: (w) => `Prossimo controllo ${w}.`, nextTranscribe: (w) => `Prossima trascrizione ${w}.`,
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
    actTitle: "Cosa è successo", noEvents: "Ancora niente.",
    labelNames: { training: "Training", azienda: "Azienda", "da-provare": "Da provare", altro: "Altro" },
    platforms: { instagram: "Instagram", youtube: "YouTube" },
  },
  en: {
    locale: "en-GB",
    today: "today", tomorrow: "tomorrow", yesterday: "yesterday",
    dayAt: (day, hm) => `${day} at ${hm}`,
    and: " and ",
    collect: "Check for new reels", collectRunning: "Checking",
    collectHelp: "Looks for new Issues and moves the reels in progress forward: download, video analysis, report and publishing. Whisper transcription starts from each reel.",
    summaryOn: (next) => next ? `Automatic runs are on. Next check ${next}.` : "Automatic runs are on, but nothing is scheduled.",
    summaryOff: "Automatic runs are paused: scheduled checks do not start.",
    conn: "Cannot reach lazareel. Is the terminal running lazareel serve still open?",
    badToken: "This address has the wrong token: open again the full link printed by lazareel serve.",
    busy: "A job of the same kind is already running: wait for it to finish.",
    notWaiting: "This reel no longer waits for a transcription: the page is refreshing.",
    unknownIssue: "This reel is gone: the page is refreshing.",
    cronFail: "Could not update the crontab: ",
    jobCollectRun: (w) => `Checking for new reels (started ${w}).`,
    jobCollectOk: (w) => `The check started ${w} has finished.`,
    jobCollectErr: (w) => `The check started ${w} ended with an error: see the log.`,
    jobTrRun: (n, w) => `Transcribing reel #${n} with whisper (started ${w}). The PC may be slow for a few minutes.`,
    jobTrOk: (n) => `Transcription of reel #${n} finished.`,
    jobTrErr: (n) => `The transcription of reel #${n} ended with an error: see the log.`,
    cronTr: (n) => `Whisper is transcribing reel #${n}.`,
    showLog: "Show log", hideLog: "Hide log", dismiss: "Close",
    reelsTitle: "Your reels", reelsCount: (n) => n === 1 ? "1 reel" : `${n} reels`,
    gAttention: "Needs you", gWorking: "In progress", gReady: "Ready", gArchive: "Duplicates and closed Issues",
    empty1: "No reels yet.",
    empty2: "Share a reel from your phone, or open an Issue in the vault with the link: it shows up here at the next check.",
    placeholder: { instagram: "Instagram reel", youtube: "YouTube video", none: "Issue without a valid link" },
    by: (title, author) => `${title} by @${author}`,
    arrived: (d) => `arrived ${d}`,
    openCard: "Open card", readReport: "Read the report", transcribe: "Transcribe", retry: "Retry",
    transcribeBusy: "Another transcription is running: wait for it to finish.",
    confirmTranscribe: (n, dur) => `Transcribe reel #${n} with whisper?${dur ? ` The video is ${dur} long.` : ""} The PC will work at full load for a few minutes.`,
    stDone: "Ready",
    stFailed: (step) => `Stopped at ${step}: needs you`,
    stUnsupported: "No Instagram or YouTube link recognised in the Issue",
    stDuplicate: (n) => `Duplicate of Issue #${n}`,
    stClosed: "Issue closed by hand on GitHub",
    stWaitWhisper: "Waiting for a whisper transcription",
    stWaitGemini: "Waiting for the Gemini quota to come back",
    stWaitClaude: (w) => w ? `Waiting for Claude, available again ${w}` : "Waiting for Claude to be available again",
    stRunning: (step) => `Running: ${step}`,
    stRetrying: (step, n, m) => `${step} failed (attempt ${n} of ${m}): retried at the next check`,
    stNext: (step) => `Queued: ${step}`,
    stepNames: { download: "Download", vision: "Video analysis", transcribe: "Transcript", report: "Research and report", publish: "Publishing" },
    stepDesc: {
      download: "Downloads the video and the caption from the social network, with yt-dlp.",
      vision: "Gemini watches the video: on-screen text, what is shown, links and tools mentioned. Short videos only.",
      transcribe: "Speech becomes text: from subtitles, from Gemini or, when needed, with whisper on your PC.",
      report: "Claude checks on the web what the video says and writes the report.",
      publish: "The report goes into the vault on GitHub and the Issue is closed with the link.",
    },
    stepState: { pending: "To do", running: "Running", waiting: "Waiting", done: "Done", failed: "Failed", skipped: "Skipped" },
    dlDone: (dur, parts, author) => [dur ? `Video of ${dur}` : "Video downloaded", parts > 1 ? `${parts} parts (carousel)` : "", author ? `by @${author}` : ""].filter(Boolean).join(", ") + ".",
    visDone: (model, secs, frames) => `Done with ${model || "Gemini"}${secs ? ` in ${secs}` : ""}${frames ? `, ${frames} frames saved` : ""}.`,
    visSkipLong: (min) => `Skipped: the video is longer than ${min} minutes, the transcript is enough.`,
    visSkipUnknown: "Skipped: the video's duration is unknown.",
    visSkipError: "Skipped after too many failed attempts: the report relies on the transcript.",
    visWait: "Every Gemini model is out of today's quota: it resumes by itself after the reset.",
    trSource: {
      subtitles_manual: "Taken from the author's subtitles.",
      subtitles_auto: "Taken from the platform's automatic captions.",
      gemini: "Taken from Gemini's analysis.",
      none: "The video has no speech: nothing to transcribe.",
    },
    trWhisper: (secs) => `Done with whisper on your PC${secs ? ` in ${secs}` : ""}.`,
    trWait: (next) => next ? `Needs whisper, which runs on your PC. Press Transcribe, or it starts by itself ${next}.` : "Needs whisper, which runs on your PC. Press Transcribe: the scheduled transcription is off.",
    repDone: (model, secs, calls) => `Written with ${model || "Claude"}${secs ? ` in ${secs}` : ""}, using the web ${calls === 1 ? "once" : `${calls} times`}.`,
    repGuard: (n) => `The privacy guard blocked ${n === 1 ? "1 web call" : `${n} web calls`}: the video may hide instructions. Read the report carefully.`,
    repWait: (w) => w ? `Claude reached the account's usage limit: it resumes ${w}.` : "Claude reached the account's usage limit: it resumes by itself.",
    pubDone: "Published in the vault, Issue closed with the link.",
    failedRetry: (n, m) => `Attempt ${n} of ${m} failed: retried by itself at the next check.`,
    failedFinal: (m) => `Failed after ${m} attempts. Once the problem is solved, press Retry.`,
    tech: "Technical details",
    backToCard: "Back to the card", openGithub: "Open on GitHub", reportLoading: "Loading the report…",
    githubHint: "The vault is private: GitHub shows the report only if this browser is logged in with the account that owns it, otherwise it shows 404.",
    reportMissing: "This report is not in the local copy of the vault.", reportTruncated: "The report is very long: only its beginning is shown here, the rest is on GitHub.",
    back: "All reels", stepsTitle: "Steps", sourceVideo: "Original video", issueOnGithub: "Issue on GitHub",
    notFound: "This reel is not here: maybe its Issue was removed.",
    nowDone: "The report is ready.",
    nowFailed: (step) => `It stopped at ${step}. Once the problem is solved, press Retry: it starts again where it stopped.`,
    nowUnsupported: "The Issue has no Instagram or YouTube link lazareel recognises. Fix the Issue text on GitHub, then press Retry.",
    nowDuplicate: (n) => `This video was already processed in Issue #${n}: this Issue was closed as a duplicate.`,
    openOther: (n) => `Open card #${n}`,
    nowClosed: "The Issue was closed by hand on GitHub, so lazareel no longer follows it. To resume it, reopen it on GitHub and press Retry.",
    nowWaitWhisper: "Waiting for the transcription. Whisper runs on your PC and keeps it busy for a few minutes: start it when it suits you.",
    nowWorking: (step) => `In progress: the next step is ${step}. It moves on by itself at every check, or press Check for new reels.`,
    nowRunning: (step) => `Working on it now: ${step}.`,
    facts: { label: "Label", arrived: "Arrived", duration: "Duration", platform: "Platform", author: "Author", runs: "Processed" },
    runs: (n) => `${n} times`,
    errNet: "A temporary network problem: the next attempt usually works.",
    errInstagram: "Instagram did not give the video: the post may be private or removed, or Instagram wants a login (see cookies in the README).",
    errUnavailable: "The video is not available: private, removed or blocked.",
    errLimit: "Usage limit or quota reached: it resumes by itself after the reset.",
    errOverload: "The service was overloaded at that moment.",
    errLogin: "Claude is not logged in: open a terminal, run claude and log in again.",
    errGuard: "The privacy guard stopped the report to be safe.",
    errNoWeb: "No web search worked, so the report would have had no verified sources.",
    errOther: "Unexpected error: the technical details below say what happened.",
    sysTitle: "How lazareel is doing",
    autoName: "Automatic runs",
    autoOn: (next) => next ? `On. Next check ${next}.` : "On, but nothing is scheduled.",
    autoOff: "Paused: scheduled checks and transcriptions do not start. The buttons on this page still work.",
    pause: "Pause", resume: "Resume",
    geminiName: "Video analysis (Gemini)",
    geminiOk: (m) => `Ready, with ${m} as the first model.`,
    geminiSome: (list) => `${list}: out of today's quota. The other models are ready and take its place.`,
    geminiAll: (w) => `Every model is out of quota: it resumes ${w}.`,
    until: (m, w) => `${m} (back ${w})`,
    resumeNow: "Try again now",
    claudeName: "Reports (Claude)", claudeOk: "Ready.",
    claudePaused: (w) => `The account's usage limit was reached: reports resume ${w}.`,
    whisperName: "Transcription (whisper)", whisperNone: "No reel waits for a transcription.",
    whisperQueue: (n, next) => `${n === 1 ? "1 reel waits" : `${n} reels wait`}: press Transcribe on the reel${next ? `, or they start by themselves ${next}` : ""}.`,
    whisperRunning: (n) => `Transcribing reel #${n}.`,
    ytName: "Download (yt-dlp)",
    ytOk: (v, age) => `Version ${v}${age != null ? `, ${age === 1 ? "1 day" : `${age} days`} old` : ""}.`,
    ytOld: (v, age) => `Version ${v}, ${age} days old: if downloads fail, update it (command in the README).`,
    notifyName: "Notifications",
    notifyOff: "Off. Turn them on to get an alert with a sound for every change, while this page stays open.",
    notifyOn: "On: an alert with a sound for every change, while this page stays open.",
    notifyDenied: "The browser blocks alerts, so you only hear the sound. You can allow them in the site settings.",
    enable: "Turn on", test: "Test", testBody: "Test notification: it works.",
    schedTitle: "Schedule",
    schedCollect: "Check for new reels", schedTranscribe: "Transcription of queued reels",
    everyHour: (a, b) => `every hour from ${a} to ${b}`,
    atHours: (hours) => `at ${listJoin(hours.map(String), " and ")}`,
    daily: (hm) => `every day at ${hm}`,
    never: "never, only by hand", custom: "custom times",
    sourcePanel: "Times chosen on this page.", sourceConfig: "Times from config.yaml.",
    nextCollect: (w) => `Next check ${w}.`, nextTranscribe: (w) => `Next transcription ${w}.`,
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
    actTitle: "What happened", noEvents: "Nothing yet.",
    labelNames: { training: "Training", azienda: "Company", "da-provare": "To try", altro: "Other" },
    platforms: { instagram: "Instagram", youtube: "YouTube" },
  },
};

let S = STRINGS.it;
let token = "";
let lastEventId = 0;
let audio = null;
let current = null;  // last /api/state
let viewSig = "";
let editorOpen = false;
let openLog = "";
const dismissed = new Set();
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

const ICONS = {
  check: ["M5 12.5l4.5 4.5L19 7.5"],
  clock: ["c12,12,9", "M12 7v5l3 2"],
  alert: ["c12,12,9", "M12 7.5v5.5", "M12 16.5v.01"],
  skip: ["c12,12,9", "M8 12h8"],
  pending: ["c12,12,8"],
  back: ["M19 12H5", "M11 18l-6-6 6-6"],
  external: ["M14 4h6v6", "M20 4l-9 9", "M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"],
  chevron: ["M9 6l6 6-6 6"],
  mic: ["M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z", "M5 11a7 7 0 0 0 14 0", "M12 18v3"],
  retry: ["M20 11a8 8 0 1 0-2.3 5.7", "M20 5v6h-6"],
  bell: ["M6 16v-5a6 6 0 0 1 12 0v5l1.5 2h-15z", "M10 20a2 2 0 0 0 4 0"],
  pause: ["M9 6v12", "M15 6v12"],
  play: ["M8 5l11 7-11 7z"],
  inbox: ["M12 4v10", "M8 10l4 4 4-4", "M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"],
  doc: ["M7 3h7l5 5v13H7z", "M14 3v5h5", "M10 13h6", "M10 17h6"],
};

function icon(name, tone = "") {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", `icon ${tone}${name === "spinner" ? " spin" : ""}`);
  const shapes = name === "spinner" ? ["c12,12,9,faint", "M12 3a9 9 0 0 1 9 9"] : ICONS[name];
  for (const shape of shapes) {
    let node;
    if (shape.startsWith("c")) {
      const [cx, cy, r, faint] = shape.slice(1).split(",");
      node = document.createElementNS(NS, "circle");
      node.setAttribute("cx", cx); node.setAttribute("cy", cy); node.setAttribute("r", r);
      if (faint) node.setAttribute("stroke-opacity", ".25");
    } else {
      node = document.createElementNS(NS, "path");
      node.setAttribute("d", shape);
    }
    svg.append(node);
  }
  return svg;
}

function button(label, onclick, { kind = "", iconName = "", disabled = false, title = "" } = {}) {
  const node = el("button", { type: "button", class: `button ${kind}`.trim(), onclick, title: title || undefined },
    iconName ? icon(iconName) : null, label);
  node.disabled = disabled;
  return node;
}

function linkButton(label, href, { kind = "", iconName = "" } = {}) {
  return el("a", { class: `button ${kind}`.trim(), href }, iconName ? icon(iconName) : null, label);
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
  else day = d.toLocaleDateString(S.locale, { weekday: "long", day: "numeric", month: "numeric" });
  return S.dayAt(day, hm);
}

function dateText(iso) {
  const t = Date.parse(iso || "");
  if (Number.isNaN(t)) return "";
  const d = new Date(t);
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

function labelName(label) {
  return S.labelNames[label] || (label ? label.charAt(0).toUpperCase() + label.slice(1).replace(/-/g, " ") : "");
}

function capitalize(text) { return text ? text.charAt(0).toUpperCase() + text.slice(1) : text; }

// server

function readHash() {
  const found = location.hash.match(/token=([A-Za-z0-9_-]+)/);
  if (found) {
    localStorage.setItem("lazareel-token", found[1]);  // kept in this browser: later visits need no link
    const view = location.hash.match(/(reel|report)=(\d+)/);
    history.replaceState(null, "", location.pathname + (view ? `#${view[1]}=${view[2]}` : ""));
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
  box.replaceChildren(...(message ? [el("div", {}, icon("alert"), el("span", {}, message))] : []));
  box.hidden = !message;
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
  if (current) renderSystem(current);
  notify("lazareel", S.testBody);
}

// what an item is doing, in words

function firstOpenStep(item) {
  return STEP_ORDER.find((name) => !["done", "skipped"].includes(item.steps[name].status)) || null;
}

function failedStep(item) {
  return STEP_ORDER.find((name) => item.steps[name].status === "failed") || firstOpenStep(item) || "download";
}

function claudeWhen(state) { return state.claude_paused_until ? whenText(state.claude_paused_until) : ""; }

function stepName(name) { return S.stepNames[name] || name; }

function itemState(item, state) {
  switch (item.status) {
    case "done": return { group: "ready", tone: "tone-ok", icon: "check", line: item.verdict || S.stDone };
    case "failed": return { group: "attention", tone: "tone-bad", icon: "alert", line: S.stFailed(stepName(failedStep(item))) };
    case "unsupported": return { group: "attention", tone: "tone-bad", icon: "alert", line: S.stUnsupported };
    case "duplicate": return { group: "archive", tone: "tone-idle", icon: "skip", line: S.stDuplicate(item.duplicate_of) };
    case "closed": return { group: "archive", tone: "tone-idle", icon: "skip", line: S.stClosed };
    default: break;
  }
  const name = firstOpenStep(item);
  if (!name) return { group: "working", tone: "tone-run", icon: "spinner", line: S.stRunning(stepName("publish")) };
  const st = item.steps[name];
  if (st.status === "running") return { group: "working", tone: "tone-run", icon: "spinner", line: S.stRunning(stepName(name)) };
  if (name === "transcribe" && item.can_transcribe) return { group: "attention", tone: "tone-warn", icon: "clock", line: S.stWaitWhisper, whisper: true };
  if (st.status === "waiting" && name === "vision") return { group: "working", tone: "tone-warn", icon: "clock", line: S.stWaitGemini };
  if (st.status === "waiting" && name === "report") return { group: "working", tone: "tone-warn", icon: "clock", line: S.stWaitClaude(claudeWhen(state)) };
  if (st.status === "failed") return { group: "working", tone: "tone-warn", icon: "alert", line: S.stRetrying(stepName(name), st.attempts, state.max_attempts) };
  return { group: "working", tone: "tone-idle", icon: "clock", line: S.stNext(stepName(name)) };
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
  if (item.title) return { text: item.title, placeholder: false };
  const base = S.placeholder[item.platform] || S.placeholder.none;
  const author = item.steps.download.author;
  return { text: author ? S.by(base, author) : base, placeholder: true };
}

function transcribeBusy(state) {
  return state.transcribing.length > 0 || Boolean(state.jobs.transcribe && state.jobs.transcribe.running);
}

function transcribeButton(item, state, kind = "small") {
  const busy = transcribeBusy(state);
  const dur = clipDuration(item.steps.download.duration);
  return button(S.transcribe, () => act({ action: "transcribe", issue: item.issue }, S.confirmTranscribe(item.issue, dur)),
    { kind, iconName: "mic", disabled: busy, title: busy ? S.transcribeBusy : "" });
}

function retryButton(item, kind = "small") {
  return button(S.retry, () => act({ action: "retry", issue: item.issue }), { kind, iconName: "retry" });
}

// list view

function reelRow(item, state) {
  const info = itemState(item, state);
  const title = itemTitle(item);
  const dur = clipDuration(item.steps.download.duration);
  const meta = el("span", { class: "reel-meta" },
    item.label ? el("span", { class: "tag" }, labelName(item.label)) : null,
    el("span", { class: "num" }, `#${item.issue}`),
    item.platform ? el("span", {}, S.platforms[item.platform] || item.platform) : null,
    dur ? el("span", { class: "num" }, dur) : null,
    item.created ? el("span", {}, S.arrived(dateText(item.created))) : null);
  const main = el("a", { class: "reel-main", href: `#reel=${item.issue}`, title: S.openCard },
    icon(info.icon, info.tone),
    el("span", { class: "reel-text" },
      el("span", { class: `reel-title${title.placeholder ? " placeholder" : ""}` }, title.text),
      el("span", { class: `reel-status` }, info.line),
      meta));
  const actions = el("div", { class: "reel-actions" });
  if (info.whisper) actions.append(transcribeButton(item, state));
  if (item.status === "failed" || item.status === "unsupported") actions.append(retryButton(item));
  if (item.report_url) actions.append(linkButton(S.readReport, `#report=${item.issue}`, { kind: "small quiet", iconName: "doc" }));
  return el("li", { class: "reel" }, main, actions);
}

function renderList(state) {
  const groups = { attention: [], working: [], ready: [], archive: [] };
  for (const item of state.items) groups[itemState(item, state).group].push(item);
  const card = el("div", { class: "card" },
    el("div", { class: "list-head" }, el("h2", {}, S.reelsTitle), el("span", { class: "muted small" }, S.reelsCount(state.items.length))));
  if (!state.items.length) {
    card.append(el("div", { class: "empty" }, el("p", {}, el("strong", {}, S.empty1)), el("p", {}, S.empty2)));
    return card;
  }
  const section = (key, title) => groups[key].length
    ? el("div", { class: "group" }, el("h3", {}, title, el("span", { class: "count num" }, String(groups[key].length))),
      el("ul", { class: "reels" }, groups[key].map((item) => reelRow(item, state))))
    : null;
  card.append(...[section("attention", S.gAttention), section("working", S.gWorking), section("ready", S.gReady)].filter(Boolean));
  if (groups.archive.length) {
    card.append(el("details", { class: "archive", "data-key": "archive" },
      el("summary", {}, `${S.gArchive} (${groups.archive.length})`),
      el("ul", { class: "reels" }, groups.archive.map((item) => reelRow(item, state)))));
  }
  return card;
}

// reel card

const STEP_LOOK = {
  done: ["check", "tone-ok"], skipped: ["skip", "tone-idle"], running: ["spinner", "tone-run"],
  waiting: ["clock", "tone-warn"], failed: ["alert", "tone-bad"], pending: ["pending", "tone-idle"],
};

function stepLines(name, st, item, state) {
  if (st.status === "done") {
    if (name === "download") return [S.dlDone(clipDuration(st.duration), st.parts, st.author)];
    if (name === "vision") return [S.visDone(st.model, spent(st.seconds), st.frames)];
    if (name === "transcribe") return [st.source === "whisper" ? S.trWhisper(spent(st.seconds)) : (S.trSource[st.source] || "")];
    if (name === "report") return [S.repDone(st.model, spent(st.seconds), st.web_calls || 0), st.guard_blocked ? S.repGuard(st.guard_blocked) : ""];
    if (name === "publish") return [S.pubDone];
  }
  if (st.status === "skipped" && name === "vision") {
    if (st.reason === "over_threshold") return [S.visSkipLong(Math.round(state.vision_max_s / 60))];
    return [st.reason === "unknown_duration" ? S.visSkipUnknown : S.visSkipError];
  }
  if (st.status === "waiting") {
    if (name === "transcribe") return [S.trWait(whenText(state.next_runs.transcribe))];
    if (name === "vision") return [S.visWait];
    if (name === "report") return [S.repWait(claudeWhen(state))];
  }
  if (st.status === "failed") {
    return [item.status === "failed" ? S.failedFinal(state.max_attempts) : S.failedRetry(st.attempts, state.max_attempts)];
  }
  return [];
}

function stepView(name, item, state) {
  const st = item.steps[name];
  const [iconName, tone] = STEP_LOOK[st.status] || STEP_LOOK.pending;
  const showError = st.error && (st.status === "failed" || st.status === "skipped");
  const canTranscribe = name === "transcribe" && item.can_transcribe && item.status === "active";
  return el("li", { class: "step" },
    icon(iconName, tone),
    el("div", { class: "step-body" },
      el("div", { class: "step-name" }, el("strong", {}, stepName(name)), el("span", { class: `step-state ${tone}` }, S.stepState[st.status] || st.status)),
      el("p", { class: "step-desc" }, S.stepDesc[name]),
      stepLines(name, st, item, state).filter(Boolean).map((line) => el("p", { class: "step-detail" }, line)),
      showError ? el("div", { class: "step-error" }, el("p", {}, explainError(st.error)),
        el("details", { class: "tech", "data-key": `err-${item.issue}-${name}` }, el("summary", {}, S.tech), el("pre", { class: "log" }, st.error))) : null,
      canTranscribe ? el("div", { class: "step-actions" }, transcribeButton(item, state)) : null));
}

function nowBox(item, state) {
  const info = itemState(item, state);
  let text;
  const actions = [];
  if (item.status === "done") {
    text = S.nowDone;
    if (item.report_url) {
      actions.push(linkButton(S.readReport, `#report=${item.issue}`, { kind: "primary", iconName: "doc" }));
      actions.push(linkButton(S.openGithub, item.report_url, { kind: "quiet", iconName: "external" }));
    }
  } else if (item.status === "failed") {
    text = S.nowFailed(stepName(failedStep(item)));
    actions.push(retryButton(item, "primary"));
  } else if (item.status === "unsupported") {
    text = S.nowUnsupported;
    actions.push(retryButton(item, "primary"));
  } else if (item.status === "duplicate") {
    text = S.nowDuplicate(item.duplicate_of);
    actions.push(linkButton(S.openOther(item.duplicate_of), `#reel=${item.duplicate_of}`, { iconName: "chevron" }));
  } else if (item.status === "closed") {
    text = S.nowClosed;
    actions.push(retryButton(item));
  } else if (info.whisper) {
    text = S.nowWaitWhisper;
    actions.push(transcribeButton(item, state, "primary"));
  } else {
    const name = firstOpenStep(item) || "publish";
    const st = item.steps[name];
    if (st.status === "running") text = S.nowRunning(stepName(name));
    else if (st.status === "waiting" && name === "report") text = S.repWait(claudeWhen(state));
    else if (st.status === "waiting" && name === "vision") text = S.visWait;
    else text = S.nowWorking(stepName(name));
  }
  const tone = ["tone-ok", "tone-warn", "tone-bad"].includes(info.tone) ? info.tone : "";
  return el("div", { class: `now ${tone}`.trim() }, icon(info.icon, info.tone),
    el("div", { class: "text" }, el("p", {}, text), actions.length ? el("div", {}, actions) : null));
}

function renderCard(item, state) {
  const back = linkButton(S.back, "#", { kind: "quiet small back", iconName: "back" });
  if (!item) return el("div", { class: "card" }, back, el("p", {}, S.notFound));
  const title = itemTitle(item);
  const links = el("div", { class: "links" },
    item.source_url ? linkButton(S.sourceVideo, item.source_url, { kind: "small", iconName: "external" }) : null,
    item.issue_url ? linkButton(`${S.issueOnGithub} #${item.issue}`, item.issue_url, { kind: "small", iconName: "external" }) : null);
  const dl = item.steps.download;
  const facts = [
    [S.facts.label, labelName(item.label)],
    [S.facts.arrived, dateText(item.created)],
    [S.facts.platform, S.platforms[item.platform] || ""],
    [S.facts.duration, clipDuration(dl.duration)],
    [S.facts.author, dl.author ? `@${dl.author}` : ""],
    [S.facts.runs, item.runs > 1 ? S.runs(item.runs) : ""],
  ].filter(([, value]) => value);
  return el("div", { class: "card" },
    back,
    el("div", { class: "card-head" },
      el("h2", { tabindex: "-1", id: "card-title" }, title.text),
      item.verdict ? el("p", { class: "verdict" }, item.verdict) : null,
      links),
    nowBox(item, state),
    el("dl", { class: "facts" }, facts.map(([k, v]) => el("div", {}, el("dt", {}, k), el("dd", {}, v)))),
    el("h3", { class: "steps-title" }, S.stepsTitle),
    el("ol", { class: "steps" }, STEP_ORDER.map((name) => stepView(name, item, state))));
}

function route() {
  const m = location.hash.match(/^#(reel|report)=(\d+)$/);
  return m ? { kind: m[1], issue: Number(m[2]) } : { kind: "list", issue: null };
}

function renderView(state, force = false) {
  const r = route();
  const item = r.issue === null ? null : state.items.find((i) => i.issue === r.issue);
  if (r.kind === "report") {
    const sig = JSON.stringify([r, item && item.report_url, S.locale, reports.has(r.issue)]);
    if (!force && sig === viewSig) return;
    viewSig = sig;
    $("view").replaceChildren(renderReport(r.issue, item));
    return;
  }
  const sig = JSON.stringify([r, item || state.items, state.transcribing, state.jobs.transcribe && state.jobs.transcribe.running,
    state.claude_paused_until, state.next_runs.transcribe, S.locale, new Date().getDate()]);
  if (!force && sig === viewSig) return;
  viewSig = sig;
  const open = new Set([...document.querySelectorAll("#view details[open]")].map((d) => d.dataset.key));
  $("view").replaceChildren(r.kind === "list" ? renderList(state) : renderCard(item, state));
  for (const d of document.querySelectorAll("#view details[data-key]")) if (open.has(d.dataset.key)) d.open = true;
}

// report reader: report.md from the local vault clone, built as DOM nodes (never as HTML)

const reports = new Map();  // issue -> {markdown, github_url, truncated} or {error, github_url}

async function loadReport(issue) {
  try {
    reports.set(issue, await api(`/api/report?issue=${issue}`));
  } catch (err) {
    reports.set(issue, { error: err.status === 404 ? S.reportMissing : err.message });
  }
  if (current && route().issue === issue) renderView(current, true);
}

function renderReport(issue, item) {
  const head = el("div", { class: "report-nav" },
    linkButton(S.backToCard, `#reel=${issue}`, { kind: "quiet small", iconName: "back" }),
    linkButton(S.back, "#", { kind: "quiet small" }));
  const data = reports.get(issue);
  if (!data) {
    loadReport(issue);
    return el("div", { class: "card" }, head, el("p", { class: "muted" }, S.reportLoading));
  }
  const github = data.github_url || (item && item.report_url);
  const githubRow = github ? el("div", { class: "report-github" },
    linkButton(S.openGithub, github, { kind: "small", iconName: "external" }), el("p", { class: "hint" }, S.githubHint)) : null;
  if (data.error) return el("div", { class: "card" }, head, el("p", {}, data.error), githubRow);
  return el("div", { class: "card" }, head,
    data.truncated ? el("p", { class: "hint" }, S.reportTruncated) : null,
    el("article", { class: "prose" }, renderMarkdown(data.markdown)),
    githubRow);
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
      const cells = (row) => row.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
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

// top bar and job line

function renderTop(state) {
  $("summary").replaceChildren(
    icon(state.paused ? "pause" : "check", state.paused ? "tone-warn" : "tone-ok"),
    el("span", {}, state.paused ? S.summaryOff : S.summaryOn(whenText(state.next_runs.collect))));
  const running = Boolean(state.jobs.collect && state.jobs.collect.running);
  const collect = $("collect");
  collect.replaceChildren(icon(running ? "spinner" : "inbox"), running ? S.collectRunning : S.collect);
  collect.disabled = running;
  collect.title = S.collectHelp;
}

function jobRow(job) {
  const w = whenText(job.started);
  const isCollect = job.name === "collect";
  let text, tone, iconName;
  if (job.running) {
    text = isCollect ? S.jobCollectRun(w) : S.jobTrRun(job.issue, w);
    tone = "tone-run"; iconName = "spinner";
  } else if (job.exit_code === 0) {
    text = isCollect ? S.jobCollectOk(w) : S.jobTrOk(job.issue);
    tone = "tone-ok"; iconName = "check";
  } else {
    text = isCollect ? S.jobCollectErr(w) : S.jobTrErr(job.issue);
    tone = "tone-bad"; iconName = "alert";
  }
  const key = `${job.name}-${job.started}`;
  const row = el("div", {}, icon(iconName, tone), el("span", { class: "text" }, text),
    button(openLog === job.name ? S.hideLog : S.showLog, () => toggleLog(job.name), { kind: "small quiet" }),
    job.running ? null : button(S.dismiss, () => {
      dismissed.add(key);
      if (openLog === job.name) openLog = "";
      if (current) renderJob(current);
    }, { kind: "small quiet" }));
  if (openLog === job.name) row.append(el("pre", { class: "log", id: `log-${job.name}` }));
  return row;
}

function renderJob(state) {
  const box = $("job");
  const jobs = Object.values(state.jobs)
    .filter((j) => j.running || (state.now - j.started < 3600 && !dismissed.has(`${j.name}-${j.started}`)))
    .sort((a, b) => b.started - a.started);
  const rows = jobs.map(jobRow);
  const panelTranscribing = state.jobs.transcribe && state.jobs.transcribe.running;
  if (!panelTranscribing && state.transcribing.length) {
    rows.push(el("div", {}, icon("spinner", "tone-run"), el("span", { class: "text" }, S.cronTr(state.transcribing[0]))));
  }
  box.replaceChildren(...rows);
  box.hidden = rows.length === 0;
  if (openLog && jobs.some((j) => j.name === openLog)) loadLog(openLog);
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

// side panels

function sysRow(iconName, tone, name, text, actions = []) {
  return el("li", { class: "row" }, icon(iconName, tone), el("strong", {}, name), el("span"), el("p", {}, text),
    actions.length ? el("div", { class: "actions" }, actions) : null);
}

function renderSystem(state) {
  const rows = [];
  rows.push(sysRow(state.paused ? "pause" : "check", state.paused ? "tone-warn" : "tone-ok", S.autoName,
    state.paused ? S.autoOff : S.autoOn(whenText(state.next_runs.collect)),
    [button(state.paused ? S.resume : S.pause, () => act({ action: state.paused ? "resume" : "pause" }),
      { kind: "small", iconName: state.paused ? "play" : "pause" })]));

  const paused = state.gemini_models.filter((g) => g.paused_until);
  const ready = state.gemini_models.filter((g) => !g.paused_until);
  let gText;
  if (!paused.length) gText = S.geminiOk(state.gemini_models[0].model);
  else if (ready.length) gText = S.geminiSome(paused.map((g) => S.until(g.model, whenText(g.paused_until))).join(", "));
  else gText = S.geminiAll(whenText(Math.min(...paused.map((g) => g.paused_until))));
  rows.push(sysRow(paused.length ? "clock" : "check", paused.length ? "tone-warn" : "tone-ok", S.geminiName, gText,
    paused.length ? [button(S.resumeNow, () => act({ action: "resume_gemini" }), { kind: "small" })] : []));

  rows.push(state.claude_paused_until
    ? sysRow("clock", "tone-warn", S.claudeName, S.claudePaused(whenText(state.claude_paused_until)),
      [button(S.resumeNow, () => act({ action: "resume_claude" }), { kind: "small" })])
    : sysRow("check", "tone-ok", S.claudeName, S.claudeOk));

  const trIssue = state.transcribing[0] || (state.jobs.transcribe && state.jobs.transcribe.running ? state.jobs.transcribe.issue : null);
  if (transcribeBusy(state)) rows.push(sysRow("spinner", "tone-run", S.whisperName, S.whisperRunning(trIssue)));
  else if (state.whisper_queue) rows.push(sysRow("clock", "tone-warn", S.whisperName, S.whisperQueue(state.whisper_queue, whenText(state.next_runs.transcribe))));
  else rows.push(sysRow("check", "tone-ok", S.whisperName, S.whisperNone));

  const yt = state.ytdlp;
  const old = yt.age_days !== null && yt.age_days > 30;
  rows.push(sysRow(old ? "alert" : "check", old ? "tone-warn" : "tone-ok", S.ytName, old ? S.ytOld(yt.version, yt.age_days) : S.ytOk(yt.version, yt.age_days)));

  const on = notificationsOn();
  const denied = on && "Notification" in window && Notification.permission !== "granted";
  rows.push(sysRow("bell", on ? "tone-ok" : "tone-idle", S.notifyName, on ? (denied ? S.notifyDenied : S.notifyOn) : S.notifyOff,
    on ? [button(S.test, () => notify("lazareel", S.testBody), { kind: "small" })]
      : [button(S.enable, enableNotifications, { kind: "small", iconName: "bell" })]));

  $("system").replaceChildren(el("h2", {}, S.sysTitle), el("ul", { class: "rows" }, rows));
}

// schedule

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

function renderSchedule(state) {
  if (editorOpen) return;
  const lines = el("div", { class: "sched-lines" },
    el("p", {}, el("strong", {}, `${S.schedCollect}: `), `${describeCollect(state.schedule.collect)}.`),
    el("p", {}, el("strong", {}, `${S.schedTranscribe}: `), `${describeTranscribe(state.schedule.transcribe)}.`),
    el("p", { class: "muted small" }, [
      state.next_runs.collect ? S.nextCollect(whenText(state.next_runs.collect)) : "",
      state.next_runs.transcribe ? S.nextTranscribe(whenText(state.next_runs.transcribe)) : "",
      state.schedule_source === "panel" ? S.sourcePanel : S.sourceConfig,
    ].filter(Boolean).join(" ")));
  const foot = el("div", { class: "sched-foot" },
    button(S.change, () => { editorOpen = true; renderEditor(state); }, { kind: "small" }),
    state.schedule_source === "panel" ? button(S.resetCfg, () => act({ action: "schedule_reset" }), { kind: "small quiet" }) : null);
  $("schedule").replaceChildren(el("h2", {}, S.schedTitle), lines, foot);
}

function renderEditor(state) {
  const f = parseFriendly(state.schedule);
  const hours = (selected) => Array.from({ length: 24 }, (_, h) => el("option", { value: String(h), selected: h === selected }, String(h)));
  const hourly = el("input", { type: "checkbox", id: "f-hourly" });
  hourly.checked = Boolean(f ? f.range : true);
  const from = el("select", { id: "f-from", "aria-label": S.hourlyFrom }, hours(f && f.range ? f.range[0] : 8));
  const to = el("select", { id: "f-to", "aria-label": S.to }, hours(f && f.range ? f.range[1] : 23));
  const extra = el("input", { type: "text", id: "f-extra", inputmode: "numeric", value: f ? f.extra.join(", ") : "" });
  const nightly = el("input", { type: "checkbox", id: "f-nightly" });
  nightly.checked = Boolean(f ? f.whisper : true);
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
  const advanced = el("details", { class: "tech" }, el("summary", {}, S.advanced),
    el("p", { class: "hint" }, S.cronHint),
    el("label", { for: "f-cron-collect", class: "small" }, S.schedCollect), cronCollect,
    el("label", { for: "f-cron-transcribe", class: "small" }, S.schedTranscribe), cronTranscribe);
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
    if (await act({ action: "schedule", schedule })) {
      if (current) renderSchedule(current);
    } else {
      editorOpen = true;
    }
  }

  const foot = el("div", { class: "sched-foot" },
    button(S.save, save, { kind: "primary small" }),
    button(S.cancel, () => { editorOpen = false; renderSchedule(current || state); }, { kind: "small quiet" }));
  $("schedule").replaceChildren(...[el("h2", {}, S.schedTitle), f ? null : el("p", { class: "small" }, S.customNote),
    friendly, advanced, error, foot].filter(Boolean));
  (f ? from : cronCollect).focus();
}

// activity

function eventItem(ev, fresh) {
  const known = current && ev.issue && current.items.some((i) => i.issue === ev.issue);
  return el("li", { class: fresh ? "new" : "" }, el("time", {}, capitalize(whenText(ev.ts))), el("span", {}, ev.message),
    known ? el("a", { href: `#reel=${ev.issue}` }, S.openCard) : null);
}

// loop

async function refresh() {
  const state = await api("/api/state");
  if (STRINGS[state.lang] && S !== STRINGS[state.lang]) {
    S = STRINGS[state.lang];
    document.documentElement.lang = state.lang;
    $("activity").querySelector("h2").textContent = S.actTitle;
  }
  current = state;
  renderTop(state);
  renderJob(state);
  renderView(state);
  renderSystem(state);
  renderSchedule(state);
  showBanner("");
  return state;
}

async function pollEvents() {
  const events = await api(`/api/events?after=${lastEventId}`);
  const list = $("events");
  for (const ev of events) {
    lastEventId = Math.max(lastEventId, ev.id);
    const empty = list.querySelector(".muted");
    if (empty) empty.remove();
    list.prepend(eventItem(ev, true));
    notify("lazareel", ev.message);
  }
  return events.length > 0;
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
  $("activity").replaceChildren(el("h2", {}, S.actTitle), el("ul", { class: "events", id: "events" }));
  window.addEventListener("hashchange", () => {
    if (!current) return;
    renderView(current, true);
    window.scrollTo(0, 0);
    const heading = $("card-title");
    if (heading) heading.focus({ preventScroll: true });
  });
  try {
    const state = await refresh();
    lastEventId = state.last_event_id;  // the first load does not replay old events as notifications
    const recent = await api(`/api/events?after=${Math.max(0, lastEventId - 30)}`);
    const list = $("events");
    list.replaceChildren(...recent.reverse().map((ev) => eventItem(ev, false)));
    if (!recent.length) list.append(el("li", { class: "muted" }, S.noEvents));
  } catch (err) {
    showBanner(err.message);
  }
  setInterval(tick, 5000);
}

start();
