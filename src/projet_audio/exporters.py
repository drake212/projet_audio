import json
from dataclasses import asdict, dataclass
from pathlib import Path

from projet_audio.timecodes import seconds_to_srt_time, seconds_to_txt_time


@dataclass(frozen=True)
class TranscriptSegment:
    start: float
    end: float
    text: str


def export_txt(segments: list[TranscriptSegment], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"[{seconds_to_txt_time(s.start)} - {seconds_to_txt_time(s.end)}] {s.text.strip()}" for s in segments]
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_srt(segments: list[TranscriptSegment], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    blocks = []
    for index, segment in enumerate(segments, start=1):
        blocks.append(
            f"{index}\n"
            f"{seconds_to_srt_time(segment.start)} --> {seconds_to_srt_time(segment.end)}\n"
            f"{segment.text.strip()}"
        )
    output_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def export_json(segments: list[TranscriptSegment], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(segment) for segment in segments]
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
