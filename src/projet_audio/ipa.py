import json
import re
import subprocess
from dataclasses import replace
from pathlib import Path

from projet_audio.exporters import TranscriptSegment, export_json, export_srt, export_txt


ESPEAK_VOICES = {
    "fr": "fr-fr",
    "en": "en-us",
    "ar": "ar",
}

TXT_LINE_RE = re.compile(r"^(\[[^\]]+\]\s*)(.*)$")


def output_path_for(input_path: Path) -> Path:
    return input_path.with_name(f"{input_path.stem}.ipa{input_path.suffix}")


def text_to_ipa(text: str, language: str) -> str:
    """Convertit un texte en alphabet phonétique international avec espeak-ng."""
    voice = ESPEAK_VOICES[language]
    result = subprocess.run(
        ["espeak-ng", "-q", "--ipa=3", "-v", voice, text],
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "Conversion IPA impossible avec espeak-ng.\n"
            "Installe-le avec : sudo apt install espeak-ng\n"
            f"{result.stderr}"
        )
    return " ".join(result.stdout.split())


def convert_segments_to_ipa(
    segments: list[TranscriptSegment],
    language: str,
) -> list[TranscriptSegment]:
    return [
        replace(segment, text=text_to_ipa(segment.text.strip(), language))
        for segment in segments
    ]


def export_ipa_outputs(
    segments: list[TranscriptSegment],
    output_dir: Path,
    language: str,
    stem: str,
) -> None:
    ipa_segments = convert_segments_to_ipa(segments, language)
    export_txt(ipa_segments, output_dir / f"{stem}.ipa.txt")
    export_srt(ipa_segments, output_dir / f"{stem}.ipa.srt")
    export_json(ipa_segments, output_dir / f"{stem}.ipa.json")


def convert_transcript_file(
    input_path: Path,
    language: str,
    output_path: Path | None = None,
) -> Path:
    output_path = output_path or output_path_for(input_path)
    suffix = input_path.suffix.lower()

    if suffix == ".txt":
        output_path.write_text(_convert_txt(input_path.read_text(encoding="utf-8"), language), encoding="utf-8")
    elif suffix == ".srt":
        output_path.write_text(_convert_srt(input_path.read_text(encoding="utf-8"), language), encoding="utf-8")
    elif suffix == ".json":
        output_path.write_text(_convert_json(input_path.read_text(encoding="utf-8"), language), encoding="utf-8")
    else:
        raise ValueError("Format supporté : .txt, .srt, .json")

    return output_path


def _convert_txt(content: str, language: str) -> str:
    lines = []
    for line in content.splitlines():
        match = TXT_LINE_RE.match(line)
        if match is None:
            lines.append(text_to_ipa(line.strip(), language) if line.strip() else line)
            continue
        prefix, text = match.groups()
        lines.append(f"{prefix}{text_to_ipa(text.strip(), language)}")
    return "\n".join(lines) + "\n"


def _convert_srt(content: str, language: str) -> str:
    blocks = []
    for block in content.strip().split("\n\n"):
        lines = block.splitlines()
        if len(lines) <= 2:
            blocks.append(block)
            continue
        ipa_lines = [
            text_to_ipa(line.strip(), language) if line.strip() else line
            for line in lines[2:]
        ]
        blocks.append("\n".join([lines[0], lines[1], *ipa_lines]))
    return "\n\n".join(blocks) + "\n"


def _convert_json(content: str, language: str) -> str:
    payload = json.loads(content)
    for segment in payload:
        segment["text"] = text_to_ipa(segment["text"].strip(), language)
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
