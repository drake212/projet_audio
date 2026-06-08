from typer.testing import CliRunner

from projet_audio import cli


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


def test_textgrid_multicouche_cli_creates_multitier_textgrid(tmp_path):
    runner = CliRunner()
    input_file = tmp_path / "episode.srt"
    input_file.write_text(
        "1\n"
        "00:00:00,000 --> 00:00:02,000\n"
        "Bonjour à tous\n\n"
        "2\n"
        "00:00:02,500 --> 00:00:04,000\n"
        "واش راك لاباس\n",
        encoding="utf-8",
    )

    result = runner.invoke(cli.app, ["textgrid-multicouche", str(input_file)])

    output_file = tmp_path / "episode.multitier.TextGrid"
    assert result.exit_code == 0
    assert output_file.exists()
    content = output_file.read_text(encoding="utf-8")
    assert 'name = "segments"' in content
    assert 'name = "words"' in content
    assert 'name = "ipa"' in content
    assert 'name = "prosody"' in content
