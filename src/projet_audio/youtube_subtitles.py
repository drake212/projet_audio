import html
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from yt_dlp import YoutubeDL

from projet_audio.exporters import TranscriptSegment, export_json, export_srt, export_txt


TIMECODE_RE = re.compile(
    r"(?P<start>(?:\d{2}:)?\d{2}:\d{2}\.\d{3})\s+-->\s+"
    r"(?P<end>(?:\d{2}:)?\d{2}:\d{2}\.\d{3})"
)
TAG_RE = re.compile(r"<[^>]+>")
INLINE_TIMECODE_RE = re.compile(r"<\d{2}:\d{2}:\d{2}\.\d{3}>|<\d{2}:\d{2}\.\d{3}>")


@dataclass(frozen=True)
class SubtitleChoice:
    language: str
    automatic: bool
    entries: list[dict[str, Any]]


def list_youtube_subtitles(url: str) -> dict[str, Any]:
    """Récupère les métadonnées de sous-titres YouTube sans télécharger la vidéo."""
    options = {
        "quiet": True,
        "skip_download": True,
        "noplaylist": True,
    }
    with YoutubeDL(options) as ydl:
        return ydl.extract_info(url, download=False)


def choose_best_subtitle(info: dict[str, Any], language: str) -> SubtitleChoice | None:
    """Choisit les sous-titres manuels, puis automatiques, pour une langue exacte."""
    subtitles = info.get("subtitles") or {}
    if language in subtitles:
        return SubtitleChoice(language=language, automatic=False, entries=subtitles[language])

    automatic_captions = info.get("automatic_captions") or {}
    if language in automatic_captions:
        return SubtitleChoice(language=language, automatic=True, entries=automatic_captions[language])

    return None


def download_youtube_subtitles(
    url: str,
    language: str,
    output_dir: Path,
    automatic: bool = False,
) -> Path | None:
    """Télécharge des sous-titres YouTube en WebVTT avec yt-dlp."""
    output_dir.mkdir(parents=True, exist_ok=True)
    options = {
        "quiet": True,
        "skip_download": True,
        "noplaylist": True,
        "outtmpl": str(output_dir / "%(title).80s.%(ext)s"),
        "subtitlesformat": "vtt",
        "subtitleslangs": [language],
        "writeautomaticsub": automatic,
        "writesubtitles": not automatic,
    }

    before = {path.resolve() for path in output_dir.glob(f"*.{language}.vtt")}
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=True)
        expected = Path(ydl.prepare_filename(info)).with_suffix(f".{language}.vtt")
        if expected.exists():
            return expected

    candidates = sorted(
        output_dir.glob(f"*.{language}.vtt"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    for candidate in candidates:
        if candidate.resolve() not in before:
            return candidate
    return candidates[0] if candidates else None


def parse_vtt(path: Path) -> list[TranscriptSegment]:
    """Convertit un fichier WebVTT en segments internes."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    segments: list[TranscriptSegment] = []
    index = 0

    while index < len(lines):
        line = lines[index].strip()
        match = TIMECODE_RE.match(line)
        if match is None:
            index += 1
            continue

        start = _parse_vtt_time(match.group("start"))
        end = _parse_vtt_time(match.group("end"))
        index += 1
        text_lines = []
        while index < len(lines) and lines[index].strip():
            text = _clean_vtt_text(lines[index])
            if text:
                text_lines.append(text)
            index += 1

        text = " ".join(text_lines).strip()
        if text and not _is_duplicate_segment(segments, start, end, text):
            segments.append(TranscriptSegment(start=start, end=end, text=text))

    return segments


def convert_subtitles_to_outputs(vtt_path: Path, output_stem: Path) -> list[TranscriptSegment]:
    """Exporte un VTT YouTube en TXT/SRT/JSON via les exports existants."""
    segments = parse_vtt(vtt_path)
    export_txt(segments, output_stem.with_suffix(".txt"))
    export_srt(segments, output_stem.with_suffix(".srt"))
    export_json(segments, output_stem.with_suffix(".json"))
    return segments


def _parse_vtt_time(value: str) -> float:
    parts = value.split(":")
    if len(parts) == 2:
        hours = 0
        minutes, seconds = parts
    else:
        hours, minutes, seconds = parts

    secs, milliseconds = seconds.split(".")
    return (
        int(hours) * 3600
        + int(minutes) * 60
        + int(secs)
        + int(milliseconds) / 1000
    )


def _clean_vtt_text(value: str) -> str:
    value = INLINE_TIMECODE_RE.sub("", value)
    value = TAG_RE.sub("", value)
    return " ".join(html.unescape(value).split())


def _is_duplicate_segment(
    segments: list[TranscriptSegment],
    start: float,
    end: float,
    text: str,
) -> bool:
    if not segments:
        return False
    previous = segments[-1]
    return previous.start == start and previous.end == end and previous.text == text
