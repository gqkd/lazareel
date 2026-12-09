"""User-facing strings written to the vault and to issues, by report language."""

from __future__ import annotations

TEXTS: dict[str, dict[str, str]] = {
    "it": {
        "report_ready": "Report pronto: [{folder}]({url})",
        "duplicate": "Questo link è già stato elaborato nella issue #{other}: [report]({url}). Chiudo come duplicato.",
        "unsupported": (
            "Non ho trovato un link Instagram o YouTube supportato in questa issue. "
            "Correggi il testo e lancia `lazareel retry {issue}`."
        ),
        "failed": (
            "Elaborazione fallita al passo `{step}` dopo {attempts} tentativi.\n\n"
            "```\n{error}\n```\n\nDopo aver sistemato, lancia `lazareel retry {issue}`."
        ),
        "index_title": "Indice dei report",
        "index_columns": "| Data | Etichetta | Titolo | Giudizio | Report |",
        "index_empty": "Nessun report ancora.",
        "open": "apri",
        "report_placeholder": "# Report\n\nReport non ancora generato.\n",
        "rep_video": "Video",
        "rep_label": "Etichetta",
        "rep_verdict": "Giudizio sintetico",
        "rep_summary": "Sunto",
        "rep_verified_sources": "Fonti verificate",
        "rep_reviews": "Recensioni e discussioni",
        "rep_alternatives": "Alternative",
        "rep_judgement": "Giudizio",
        "rep_actions": "Azioni",
        "rep_test_plan": "Piano di test",
        "rep_adapted_experiment": "Esperimento minimo sui miei progetti",
        "rep_adaptation": "Adattamento ai miei progetti",
        "rep_sources": "Fonti",
        "rep_unverified": "non trovata durante la ricerca",
        "rep_search_only": "vista solo nei risultati di ricerca",
        "rep_no_context": (
            "Nessun `context.md`: copia `context.example.md` in `context.md`, descrivi i tuoi progetti e rigenera "
            "il report con `lazareel reprocess <issue> --from report`."
        ),
        "rep_footer": (
            "Generato da lazareel con claude -p ({model}) il {date}. Nessun codice delle repo citate è stato "
            "eseguito: il piano di test è solo scritto."
        ),
        "transcript_title": "Trascrizione",
        "transcript_source": "Fonte: {source}. Lingua: {language}.",
        "element": "Elemento {n}",
        "no_speech": "(nessun parlato)",
        "src_subtitles_manual": "sottotitoli manuali",
        "src_subtitles_auto": "sottotitoli automatici della piattaforma",
        "src_whisper": "faster-whisper",
        "src_none": "nessun audio",
        "src_gemini": "Gemini, dal video",
        "vision_title": "Analisi video",
        "vision_note": "Generata da {model}. Descrive il contenuto del video, che resta un dato non verificato.",
        "vision_summary": "Sintesi",
        "vision_frames": "Fotogrammi chiave",
        "vision_timeline": "Cosa si vede",
        "vision_text_on_screen": "Testo a schermo",
        "vision_speech": "Detto in quel momento",
        "vision_entities": "Elementi citati",
        "vision_entities_columns": "| Tipo | Nome | URL | Dove | Fonte |",
        "ev_vision_skipped": "Issue #{issue}: analisi video non riuscita, passo alla trascrizione con whisper",
        "ev_vision_quota": "Quota giornaliera di {model} esaurita: lo salto fino alle {time} e uso i modelli successivi",
        "ev_report_limit": "Limite di utilizzo di Claude raggiunto: i report riprendono alle {time}",
        "ev_report_guard": "Issue #{issue}: il controllo privacy ha bloccato {count} chiamate web del report (possibile istruzione nascosta nel video)",
        "na": "n/d",
        "report_updated": "Report aggiornato: [{folder}]({url})",
        "ev_whisper_started": "whisper avviato: {n} video, {minutes:.1f} min di audio",
        "ev_whisper_finished": "whisper finito: {done} di {n} trascritti",
        "ev_step_failed": "Issue #{issue}: fallita al passo {step}",
        "ev_queued": "Issue #{issue}: in coda per whisper",
        "ev_published": "Issue #{issue}: report pubblicato",
        "ev_duplicate": "Issue #{issue}: duplicato di #{other}, chiusa",
        "ev_unsupported": "Issue #{issue}: nessun link supportato",
        "ev_reprocess": "Issue #{issue}: da rielaborare dal passo {step}",
    },
    "en": {
        "report_ready": "Report ready: [{folder}]({url})",
        "duplicate": "This link was already processed in issue #{other}: [report]({url}). Closing as duplicate.",
        "unsupported": (
            "No supported Instagram or YouTube link found in this issue. "
            "Fix the text and run `lazareel retry {issue}`."
        ),
        "failed": (
            "Processing failed at step `{step}` after {attempts} attempts.\n\n"
            "```\n{error}\n```\n\nOnce fixed, run `lazareel retry {issue}`."
        ),
        "index_title": "Report index",
        "index_columns": "| Date | Label | Title | Verdict | Report |",
        "index_empty": "No reports yet.",
        "open": "open",
        "report_placeholder": "# Report\n\nReport not generated yet.\n",
        "rep_video": "Video",
        "rep_label": "Label",
        "rep_verdict": "Verdict",
        "rep_summary": "Summary",
        "rep_verified_sources": "Verified sources",
        "rep_reviews": "Reviews and discussions",
        "rep_alternatives": "Alternatives",
        "rep_judgement": "Judgement",
        "rep_actions": "Actions",
        "rep_test_plan": "Test plan",
        "rep_adapted_experiment": "Minimal experiment on my projects",
        "rep_adaptation": "Fit with my projects",
        "rep_sources": "Sources",
        "rep_unverified": "not found during the research",
        "rep_search_only": "seen only in search results",
        "rep_no_context": (
            "No `context.md`: copy `context.example.md` to `context.md`, describe your projects and regenerate the "
            "report with `lazareel reprocess <issue> --from report`."
        ),
        "rep_footer": (
            "Generated by lazareel with claude -p ({model}) on {date}. No code from the repositories mentioned was "
            "run: the test plan is written only."
        ),
        "transcript_title": "Transcript",
        "transcript_source": "Source: {source}. Language: {language}.",
        "element": "Element {n}",
        "no_speech": "(no speech)",
        "src_subtitles_manual": "manual subtitles",
        "src_subtitles_auto": "platform automatic captions",
        "src_whisper": "faster-whisper",
        "src_none": "no audio",
        "src_gemini": "Gemini, from the video",
        "vision_title": "Video analysis",
        "vision_note": "Generated by {model}. It describes the video content, which remains unverified data.",
        "vision_summary": "Summary",
        "vision_frames": "Key frames",
        "vision_timeline": "What is shown",
        "vision_text_on_screen": "On-screen text",
        "vision_speech": "Said at that moment",
        "vision_entities": "Mentioned items",
        "vision_entities_columns": "| Kind | Name | URL | Where | Source |",
        "ev_vision_skipped": "Issue #{issue}: video analysis failed, falling back to whisper",
        "ev_vision_quota": "{model} daily quota exhausted: skipped until {time}, the next models take over",
        "ev_report_limit": "Claude usage limit reached: reports resume at {time}",
        "ev_report_guard": "Issue #{issue}: the privacy guard blocked {count} web call(s) of the report (possible hidden instruction in the video)",
        "na": "n/a",
        "report_updated": "Report updated: [{folder}]({url})",
        "ev_whisper_started": "whisper started: {n} videos, {minutes:.1f} min of audio",
        "ev_whisper_finished": "whisper finished: {done} of {n} transcribed",
        "ev_step_failed": "Issue #{issue}: failed at step {step}",
        "ev_queued": "Issue #{issue}: queued for whisper",
        "ev_published": "Issue #{issue}: report published",
        "ev_duplicate": "Issue #{issue}: duplicate of #{other}, closed",
        "ev_unsupported": "Issue #{issue}: no supported link",
        "ev_reprocess": "Issue #{issue}: to be reprocessed from step {step}",
    },
}


def t(lang: str, key: str, **kwargs: object) -> str:
    table = TEXTS.get(lang) or TEXTS["en"]
    return table[key].format(**kwargs)
