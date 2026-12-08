from lazareel.captions import parse_cues, parse_json3
from lazareel.download import choose_subtitles


def test_json3_skips_newline_events_and_clamps():
    data = {
        "events": [
            {"tStartMs": 0, "dDurationMs": 600000, "id": 1, "segs": []},
            {"tStartMs": 0, "dDurationMs": 3000, "segs": [{"utf8": "Hello"}, {"utf8": " world"}]},
            {"tStartMs": 1500, "dDurationMs": 1500, "aAppend": 1, "segs": [{"utf8": "\n"}]},
            {"tStartMs": 2000, "dDurationMs": 2000, "segs": [{"utf8": "second line."}]},
        ]
    }
    segs = parse_json3(data)
    assert [s.text for s in segs] == ["Hello world", "second line."]
    assert segs[0].end == 2.0  # clamped to the next start


ROLLING_VTT = """WEBVTT
Kind: captions

00:00:00.000 --> 00:00:02.000 align:start position:0%
first<00:00:00.500><c> line</c>

00:00:02.000 --> 00:00:02.010
first line

00:00:02.010 --> 00:00:04.000
first line
second<00:00:02.500><c> line</c>
"""


def test_vtt_rolling_dedupe():
    segs = parse_cues(ROLLING_VTT)
    assert [s.text for s in segs] == ["first line", "second line"]
    assert segs[1].start == 2.01


def test_srt():
    srt = "1\n00:00:01,000 --> 00:00:02,500\nCiao &amp; <i>benvenuti</i>\n\n2\n00:00:03,000 --> 00:00:04,000\nsecondo\n"
    segs = parse_cues(srt)
    assert [s.text for s in segs] == ["Ciao & benvenuti", "secondo"]
    assert segs[0].start == 1.0


def test_choose_auto_original_language():
    info = {"language": "en-US", "subtitles": {}, "automatic_captions": {"en": [], "en-orig": [], "it": []}}
    assert choose_subtitles(info) == ("auto", "en-orig")


def test_choose_manual_matching_language():
    info = {"language": "it", "subtitles": {"en": [], "it": []}, "automatic_captions": {"it-orig": []}}
    assert choose_subtitles(info) == ("manual", "it")


def test_choose_single_manual_without_language():
    info = {"language": None, "subtitles": {"de": [], "live_chat": []}, "automatic_captions": {}}
    assert choose_subtitles(info) == ("manual", "de")


def test_choose_none_when_ambiguous():
    info = {"language": None, "subtitles": {"de": [], "en": []}, "automatic_captions": {"en": []}}
    assert choose_subtitles(info) is None
