from pathlib import Path

from faster_whisper import WhisperModel

from projet_audio.exporters import TranscriptSegment, export_json, export_srt, export_txt


def transcribe_file(
    audio_path: Path,
    output_dir: Path,
    language: str | None = None,
    model_size: str = "small",
    device: str = "cpu",
) -> list[TranscriptSegment]:
    """Transcrit un audio avec faster-whisper et exporte TXT/SRT/JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    compute_type = "int8" if device == "cpu" else "float16"
    model = WhisperModel(model_size, device=device, compute_type=compute_type)

    raw_segments, _info = model.transcribe(
        str(audio_path),
        language=language,
        vad_filter=True,
        beam_size=5,
    )

    segments = [
        TranscriptSegment(start=s.start, end=s.end, text=s.text)
        for s in raw_segments
    ]

    base = output_dir / audio_path.stem
    export_txt(segments, base.with_suffix(".txt"))
    export_srt(segments, base.with_suffix(".srt"))
    export_json(segments, base.with_suffix(".json"))
    return segments
