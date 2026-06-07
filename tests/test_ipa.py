import json

from projet_audio import ipa
from projet_audio.exporters import TranscriptSegment


def test_convert_srt_preserves_timecodes_and_converts_text(monkeypatch, tmp_path):
    input_file = tmp_path / "episode.srt"
    input_file.write_text(
        "1\n"
        "00:00:00,000 --> 00:00:01,000\n"
        "Bonjour\n\n"
        "2\n"
        "00:00:01,000 --> 00:00:02,000\n"
        "Salut\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(ipa, "text_to_ipa", lambda text, language: f"/{language}:{text}/")

    output_file = ipa.convert_transcript_file(input_file, "fr")

    assert output_file == tmp_path / "episode.ipa.srt"
    assert output_file.read_text(encoding="utf-8") == (
        "1\n"
        "00:00:00,000 --> 00:00:01,000\n"
        "/fr:Bonjour/\n\n"
        "2\n"
        "00:00:01,000 --> 00:00:02,000\n"
        "/fr:Salut/\n"
    )


def test_convert_json_converts_segment_text(monkeypatch, tmp_path):
    input_file = tmp_path / "episode.json"
    input_file.write_text(
        json.dumps([{"start": 0, "end": 1, "text": "Hello"}]),
        encoding="utf-8",
    )

    monkeypatch.setattr(ipa, "text_to_ipa", lambda text, language: f"/{language}:{text}/")

    output_file = ipa.convert_transcript_file(input_file, "en")
    data = json.loads(output_file.read_text(encoding="utf-8"))

    assert data == [{"start": 0, "end": 1, "text": "/en:Hello/"}]


def test_export_ipa_outputs_writes_all_formats(monkeypatch, tmp_path):
    monkeypatch.setattr(ipa, "text_to_ipa", lambda text, language: f"/{language}:{text}/")

    ipa.export_ipa_outputs([TranscriptSegment(0, 1, "Bonjour")], tmp_path, "fr", "episode")

    assert (tmp_path / "episode.ipa.txt").exists()
    assert (tmp_path / "episode.ipa.srt").exists()
    assert (tmp_path / "episode.ipa.json").exists()
    assert "/fr:Bonjour/" in (tmp_path / "episode.ipa.srt").read_text(encoding="utf-8")
