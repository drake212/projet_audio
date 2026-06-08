import pytest

from projet_audio.textgrid import (
    TextGridInterval,
    TextGridTier,
    build_ipa_tier,
    build_prosody_tier,
    build_segments_tier,
    build_words_tier,
    export_multitier_textgrid,
    export_textgrid,
    parse_srt,
    parse_srt_timestamp,
    split_words_uniformly,
    write_textgrid,
)


def test_parse_srt_timestamp():
    assert parse_srt_timestamp("00:00:02,500") == 2.5
    assert parse_srt_timestamp("01:02:03,004") == 3723.004


def test_parse_srt_reads_segments_and_unicode(tmp_path):
    input_file = tmp_path / "episode.srt"
    input_file.write_text(
        "1\n"
        "00:00:00,000 --> 00:00:02,500\n"
        "Bonjour à tous\n\n"
        "2\n"
        "00:00:02,500 --> 00:00:05,200\n"
        "مرحبا\n",
        encoding="utf-8",
    )

    assert parse_srt(input_file) == [
        TextGridInterval(0, 2.5, "Bonjour à tous"),
        TextGridInterval(2.5, 5.2, "مرحبا"),
    ]


def test_write_textgrid_contains_expected_interval_tier(tmp_path):
    output_file = tmp_path / "episode.TextGrid"

    write_textgrid(
        [
            TextGridTier(
                "segments",
                [
                    TextGridInterval(0, 2.5, "Bonjour à tous"),
                    TextGridInterval(2.5, 5.2, "bɔ̃ʒuʁ"),
                ],
            )
        ],
        output_file,
    )

    content = output_file.read_text(encoding="utf-8")

    assert 'class = "IntervalTier"' in content
    assert 'name = "segments"' in content
    assert "xmin = 0" in content
    assert "xmax = 5.2" in content
    assert 'text = "Bonjour à tous"' in content
    assert 'text = "bɔ̃ʒuʁ"' in content


def test_split_words_uniformly():
    assert split_words_uniformly([TextGridInterval(0, 4, "un deux trois quatre")]) == [
        TextGridInterval(0, 1, "un"),
        TextGridInterval(1, 2, "deux"),
        TextGridInterval(2, 3, "trois"),
        TextGridInterval(3, 4, "quatre"),
    ]


def test_split_words_uniformly_single_segment_uses_approximate_durations():
    words = split_words_uniformly(TextGridInterval(0, 4, "Bonjour à tous"))

    assert words[0].text == "Bonjour"
    assert words[0].xmin == 0
    assert words[0].xmax == pytest.approx(1.333333)
    assert words[1].text == "à"
    assert words[1].xmin == pytest.approx(1.333333)
    assert words[1].xmax == pytest.approx(2.666667)
    assert words[2].text == "tous"
    assert words[2].xmin == pytest.approx(2.666667)
    assert words[2].xmax == 4


def test_multitier_textgrid_contains_segments_words_ipa_and_prosody(tmp_path):
    output_file = tmp_path / "episode.multitier.TextGrid"
    segments = [TextGridInterval(0, 2, "Bonjour")]

    write_textgrid(
        [
            build_segments_tier(segments),
            build_words_tier(segments),
            build_ipa_tier(segments),
            build_prosody_tier(segments),
        ],
        output_file,
    )
    content = output_file.read_text(encoding="utf-8")

    assert 'name = "segments"' in content
    assert 'name = "words"' in content
    assert 'name = "ipa"' in content
    assert 'name = "prosody"' in content


def test_build_prosody_tier_detects_pause():
    tier = build_prosody_tier(
        [
            TextGridInterval(0, 2, "Un"),
            TextGridInterval(2.5, 4, "Deux"),
        ]
    )

    assert TextGridInterval(2, 2.5, "pause") in tier.intervals


def test_build_prosody_tier_ignores_gap_below_threshold():
    tier = build_prosody_tier(
        [
            TextGridInterval(0, 2, "Un"),
            TextGridInterval(2.299, 4, "Deux"),
        ]
    )

    assert TextGridInterval(2, 2.299, "") in tier.intervals
    assert all(interval.text != "pause" for interval in tier.intervals)


def test_arabic_text_is_preserved_in_textgrid(tmp_path):
    output_file = tmp_path / "arabic.TextGrid"

    write_textgrid([build_segments_tier([TextGridInterval(0, 1, "واش راك لاباس")])], output_file)

    assert 'text = "واش راك لاباس"' in output_file.read_text(encoding="utf-8")


def test_quotes_are_escaped_in_textgrid(tmp_path):
    output_file = tmp_path / "quotes.TextGrid"

    write_textgrid([build_segments_tier([TextGridInterval(0, 1, 'Il dit "bonjour"')])], output_file)

    assert 'text = "Il dit ""bonjour"""' in output_file.read_text(encoding="utf-8")


def test_export_textgrid_multitier_adds_words_and_ipa_when_available(tmp_path):
    input_file = tmp_path / "episode.srt"
    input_file.write_text(
        "1\n"
        "00:00:00,000 --> 00:00:02,000\n"
        "Bonjour tous\n",
        encoding="utf-8",
    )
    (tmp_path / "episode.ipa.srt").write_text(
        "1\n"
        "00:00:00,000 --> 00:00:02,000\n"
        "bɔ̃ʒuʁ tus\n",
        encoding="utf-8",
    )

    output_file = export_textgrid(input_file, multitier=True)
    content = output_file.read_text(encoding="utf-8")

    assert output_file == tmp_path / "episode.multitier.TextGrid"
    assert 'name = "segments"' in content
    assert 'name = "words"' in content
    assert 'name = "ipa"' in content
    assert 'text = "Bonjour tous"' in content
    assert 'text = "Bonjour"' in content
    assert 'text = "tous"' in content
    assert 'text = "bɔ̃ʒuʁ tus"' in content


def test_export_multitier_textgrid_adds_empty_ipa_and_prosody_when_ipa_missing(tmp_path):
    input_file = tmp_path / "episode.srt"
    input_file.write_text(
        "1\n"
        "00:00:00,000 --> 00:00:02,000\n"
        "Bonjour\n\n"
        "2\n"
        "00:00:02,500 --> 00:00:04,000\n"
        "Salut\n",
        encoding="utf-8",
    )

    output_file = export_multitier_textgrid(input_file)
    content = output_file.read_text(encoding="utf-8")

    assert output_file == tmp_path / "episode.multitier.TextGrid"
    assert 'name = "ipa"' in content
    assert 'name = "prosody"' in content
    assert 'text = "pause"' in content
