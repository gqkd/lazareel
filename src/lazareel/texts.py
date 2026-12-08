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
        "transcript_title": "Trascrizione",
        "transcript_source": "Fonte: {source}. Lingua: {language}.",
        "element": "Elemento {n}",
        "no_speech": "(nessun parlato)",
        "src_subtitles_manual": "sottotitoli manuali",
        "src_subtitles_auto": "sottotitoli automatici della piattaforma",
        "src_whisper": "faster-whisper",
        "src_none": "nessun audio",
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
        "transcript_title": "Transcript",
        "transcript_source": "Source: {source}. Language: {language}.",
        "element": "Element {n}",
        "no_speech": "(no speech)",
        "src_subtitles_manual": "manual subtitles",
        "src_subtitles_auto": "platform automatic captions",
        "src_whisper": "faster-whisper",
        "src_none": "no audio",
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
