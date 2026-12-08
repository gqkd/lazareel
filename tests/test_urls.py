import pytest

from lazareel.urls import find_first, parse_url


@pytest.mark.parametrize(
    "url, platform, vid, canonical",
    [
        ("https://www.instagram.com/reel/AbCdEf12345/?igsh=xyz", "instagram", "AbCdEf12345",
         "https://www.instagram.com/reel/AbCdEf12345/"),
        ("https://instagram.com/reels/AbC-dE_f123/", "instagram", "AbC-dE_f123",
         "https://www.instagram.com/reel/AbC-dE_f123/"),
        ("https://www.instagram.com/p/Zz9yX8wV7u6/?randomparam=MTIz==", "instagram", "Zz9yX8wV7u6",
         "https://www.instagram.com/p/Zz9yX8wV7u6/"),
        ("https://www.instagram.com/some.user/reel/AbCdEf12345", "instagram", "AbCdEf12345",
         "https://www.instagram.com/reel/AbCdEf12345/"),
        ("https://youtu.be/aaaaaaaaaaa?si=tracking", "youtube", "aaaaaaaaaaa",
         "https://www.youtube.com/watch?v=aaaaaaaaaaa"),
        ("https://www.youtube.com/watch?v=bbbbbbbbbbb&t=42s&list=PL1", "youtube", "bbbbbbbbbbb",
         "https://www.youtube.com/watch?v=bbbbbbbbbbb"),
        ("https://m.youtube.com/shorts/ccccccccccc?feature=share", "youtube", "ccccccccccc",
         "https://www.youtube.com/watch?v=ccccccccccc"),
        ("https://www.youtube.com/live/ddddddddddd", "youtube", "ddddddddddd",
         "https://www.youtube.com/watch?v=ddddddddddd"),
    ],
)
def test_parse_supported(url, platform, vid, canonical):
    ref = parse_url(url)
    assert ref is not None
    assert (ref.platform, ref.video_id, ref.canonical_url) == (platform, vid, canonical)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.instagram.com/some.user/",
        "https://www.instagram.com/stories/some.user/123/",
        "https://www.youtube.com/watch?v=short",
        "https://www.youtube.com/@channel",
        "https://example.com/reel/AbCdEf12345/",
        "ftp://youtu.be/aaaaaaaaaaa",
    ],
)
def test_parse_unsupported(url):
    assert parse_url(url) is None


def test_find_first_skips_unsupported_and_trailing_punctuation():
    text = "look https://example.com/x and then https://youtu.be/aaaaaaaaaaa."
    ref = find_first(text)
    assert ref and ref.video_id == "aaaaaaaaaaa"


def test_find_first_none():
    assert find_first("no links here") is None
    assert find_first(None) is None


def test_same_shortcode_same_key_across_kinds():
    a = parse_url("https://www.instagram.com/reel/AbCdEf12345/?x=1")
    b = parse_url("https://www.instagram.com/p/AbCdEf12345/?y=2")
    assert a.key == b.key
