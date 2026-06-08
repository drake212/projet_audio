from projet_audio.exporters import TranscriptSegment
from projet_audio.youtube_subtitles import choose_best_subtitle, parse_vtt


def test_choose_best_subtitle_prefers_manual_over_automatic():
    info = {
        "subtitles": {"fr": [{"ext": "vtt", "url": "manual"}]},
        "automatic_captions": {"fr": [{"ext": "vtt", "url": "automatic"}]},
    }

    choice = choose_best_subtitle(info, "fr")

    assert choice is not None
    assert choice.automatic is False
    assert choice.entries == [{"ext": "vtt", "url": "manual"}]


def test_choose_best_subtitle_uses_automatic_when_manual_is_absent():
    info = {
        "subtitles": {},
        "automatic_captions": {"fr": [{"ext": "vtt", "url": "automatic"}]},
    }

    choice = choose_best_subtitle(info, "fr")

    assert choice is not None
    assert choice.automatic is True
    assert choice.entries == [{"ext": "vtt", "url": "automatic"}]


def test_choose_best_subtitle_returns_none_for_missing_language():
    info = {
        "subtitles": {"en": [{"ext": "vtt", "url": "manual"}]},
        "automatic_captions": {"ar": [{"ext": "vtt", "url": "automatic"}]},
    }

    assert choose_best_subtitle(info, "fr") is None


def test_parse_vtt_converts_segments(tmp_path):
    vtt = tmp_path / "sample.vtt"
    vtt.write_text(
        """WEBVTT

00:00:01.000 --> 00:00:03.500
Bonjour
tout le monde

00:00:04.000 --> 00:00:05.250
Au revoir
""",
        encoding="utf-8",
    )

    assert parse_vtt(vtt) == [
        TranscriptSegment(start=1.0, end=3.5, text="Bonjour tout le monde"),
        TranscriptSegment(start=4.0, end=5.25, text="Au revoir"),
    ]


def test_parse_vtt_preserves_arabic(tmp_path):
    vtt = tmp_path / "arabic.vtt"
    vtt.write_text(
        """WEBVTT
Language: ar

00:00:01.000 --> 00:00:02.000
مرحبا بالعالم
""",
        encoding="utf-8",
    )

    assert parse_vtt(vtt) == [
        TranscriptSegment(start=1.0, end=2.0, text="مرحبا بالعالم"),
    ]


def test_parse_vtt_removes_simple_webvtt_tags(tmp_path):
    vtt = tmp_path / "tags.vtt"
    vtt.write_text(
        """WEBVTT

00:00:01.000 --> 00:00:02.000
<c>Bonjour</c> <00:00:01.500><b>ami</b>
""",
        encoding="utf-8",
    )

    assert parse_vtt(vtt) == [
        TranscriptSegment(start=1.0, end=2.0, text="Bonjour ami"),
    ]
