from projet_audio.textgrid import (
    TextGridInterval,
    TextGridTier,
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

    assert 'name = "segments"' in content
    assert 'name = "words"' in content
    assert 'name = "ipa"' in content
    assert 'text = "Bonjour tous"' in content
    assert 'text = "Bonjour"' in content
    assert 'text = "tous"' in content
    assert 'text = "bɔ̃ʒuʁ tus"' in content
