from typer.testing import CliRunner

from projet_audio import cli
from projet_audio.exporters import TranscriptSegment


def test_process_calls_steps_in_order(monkeypatch):
    calls = []
    runner = CliRunner()

    def fake_download_audio(url, output_dir):
        calls.append(("download_audio", url, output_dir))
        return output_dir / "episode.m4a"

    def fake_normalize_to_wav(input_path, output_path):
        calls.append(("normalize_to_wav", input_path, output_path))
        return output_path

    def fake_transcribe_file(audio_path, output_dir, language, model_size, device):
        calls.append(("transcribe_file", audio_path, output_dir, language, model_size, device))
        return []

    monkeypatch.setattr(cli, "download_audio", fake_download_audio)
    monkeypatch.setattr(cli, "normalize_to_wav", fake_normalize_to_wav)
    monkeypatch.setattr(cli, "transcribe_file", fake_transcribe_file)

    result = runner.invoke(cli.app, ["process", "https://youtu.be/example", "fr"])

    assert result.exit_code == 0
    assert calls == [
        ("download_audio", "https://youtu.be/example", cli.AUDIO_DIR),
        ("normalize_to_wav", cli.AUDIO_DIR / "episode.m4a", cli.AUDIO_DIR / "episode.wav"),
        ("transcribe_file", cli.AUDIO_DIR / "episode.wav", cli.TRANSCRIPTS_DIR, "fr", "small", "cpu"),
    ]


def test_process_with_ipa_exports_after_transcription(monkeypatch):
    calls = []
    runner = CliRunner()

    def fake_download_audio(url, output_dir):
        calls.append(("download_audio", url, output_dir))
        return output_dir / "episode.m4a"

    def fake_normalize_to_wav(input_path, output_path):
        calls.append(("normalize_to_wav", input_path, output_path))
        return output_path

    def fake_transcribe_file(audio_path, output_dir, language, model_size, device):
        calls.append(("transcribe_file", audio_path, output_dir, language, model_size, device))
        return ["segment"]

    def fake_export_ipa_outputs(segments, output_dir, language, stem):
        calls.append(("export_ipa_outputs", segments, output_dir, language, stem))

    monkeypatch.setattr(cli, "download_audio", fake_download_audio)
    monkeypatch.setattr(cli, "normalize_to_wav", fake_normalize_to_wav)
    monkeypatch.setattr(cli, "transcribe_file", fake_transcribe_file)
    monkeypatch.setattr(cli, "export_ipa_outputs", fake_export_ipa_outputs)

    result = runner.invoke(cli.app, ["process", "https://youtu.be/example", "fr", "--ipa"])

    assert result.exit_code == 0
    assert calls == [
        ("download_audio", "https://youtu.be/example", cli.AUDIO_DIR),
        ("normalize_to_wav", cli.AUDIO_DIR / "episode.m4a", cli.AUDIO_DIR / "episode.wav"),
        ("transcribe_file", cli.AUDIO_DIR / "episode.wav", cli.TRANSCRIPTS_DIR, "fr", "small", "cpu"),
        ("export_ipa_outputs", ["segment"], cli.TRANSCRIPTS_DIR, "fr", "episode"),
    ]


def test_process_prefer_youtube_subtitles_skips_whisper(monkeypatch):
    calls = []
    runner = CliRunner()

    def fake_list_youtube_subtitles(url):
        calls.append(("list_youtube_subtitles", url))
        return {"subtitles": {"fr": [{"ext": "vtt"}]}}

    def fake_download_youtube_subtitles(url, language, output_dir, automatic=False):
        calls.append(("download_youtube_subtitles", url, language, output_dir, automatic))
        return output_dir / "episode.fr.vtt"

    def fake_convert_subtitles_to_outputs(vtt_path, output_stem):
        calls.append(("convert_subtitles_to_outputs", vtt_path, output_stem))
        return [TranscriptSegment(0, 1, "Bonjour")]

    def fail_transcribe_file(*args):
        raise AssertionError("Faster-Whisper should not be called")

    monkeypatch.setattr(cli, "list_youtube_subtitles", fake_list_youtube_subtitles)
    monkeypatch.setattr(cli, "download_youtube_subtitles", fake_download_youtube_subtitles)
    monkeypatch.setattr(cli, "convert_subtitles_to_outputs", fake_convert_subtitles_to_outputs)
    monkeypatch.setattr(cli, "transcribe_file", fail_transcribe_file)

    result = runner.invoke(
        cli.app,
        ["process", "https://youtu.be/example", "fr", "--prefer-youtube-subtitles"],
    )

    assert result.exit_code == 0
    assert calls == [
        ("list_youtube_subtitles", "https://youtu.be/example"),
        ("download_youtube_subtitles", "https://youtu.be/example", "fr", cli.TRANSCRIPTS_DIR, False),
        (
            "convert_subtitles_to_outputs",
            cli.TRANSCRIPTS_DIR / "episode.fr.vtt",
            cli.TRANSCRIPTS_DIR / "episode",
        ),
    ]


def test_process_prefer_youtube_subtitles_falls_back_to_whisper(monkeypatch):
    calls = []
    runner = CliRunner()

    def fake_list_youtube_subtitles(url):
        calls.append(("list_youtube_subtitles", url))
        return {"subtitles": {}, "automatic_captions": {}}

    def fake_download_audio(url, output_dir):
        calls.append(("download_audio", url, output_dir))
        return output_dir / "episode.m4a"

    def fake_normalize_to_wav(input_path, output_path):
        calls.append(("normalize_to_wav", input_path, output_path))
        return output_path

    def fake_transcribe_file(audio_path, output_dir, language, model_size, device):
        calls.append(("transcribe_file", audio_path, output_dir, language, model_size, device))
        return []

    monkeypatch.setattr(cli, "list_youtube_subtitles", fake_list_youtube_subtitles)
    monkeypatch.setattr(cli, "download_audio", fake_download_audio)
    monkeypatch.setattr(cli, "normalize_to_wav", fake_normalize_to_wav)
    monkeypatch.setattr(cli, "transcribe_file", fake_transcribe_file)

    result = runner.invoke(
        cli.app,
        ["process", "https://youtu.be/example", "fr", "--prefer-youtube-subtitles"],
    )

    assert result.exit_code == 0
    assert calls == [
        ("list_youtube_subtitles", "https://youtu.be/example"),
        ("download_audio", "https://youtu.be/example", cli.AUDIO_DIR),
        ("normalize_to_wav", cli.AUDIO_DIR / "episode.m4a", cli.AUDIO_DIR / "episode.wav"),
        ("transcribe_file", cli.AUDIO_DIR / "episode.wav", cli.TRANSCRIPTS_DIR, "fr", "small", "cpu"),
    ]
