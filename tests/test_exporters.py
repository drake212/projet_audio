import json

from projet_audio.exporters import TranscriptSegment, export_json, export_srt, export_txt


def test_export_txt(tmp_path):
    output = tmp_path / "out.txt"
    export_txt([TranscriptSegment(0, 1.2, "Bonjour")], output)
    assert output.read_text(encoding="utf-8") == "[00:00:00 - 00:00:01] Bonjour\n"


def test_export_srt(tmp_path):
    output = tmp_path / "out.srt"
    export_srt([TranscriptSegment(0, 1.2, "Bonjour")], output)
    assert "00:00:00,000 --> 00:00:01,200" in output.read_text(encoding="utf-8")


def test_export_json(tmp_path):
    output = tmp_path / "out.json"
    export_json([TranscriptSegment(0, 1.2, "Bonjour")], output)
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data == [{"start": 0, "end": 1.2, "text": "Bonjour"}]
