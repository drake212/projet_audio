import re
from dataclasses import dataclass
from pathlib import Path


SRT_TIMESTAMP_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})$")


@dataclass(frozen=True)
class TextGridInterval:
    xmin: float
    xmax: float
    text: str


@dataclass(frozen=True)
class TextGridTier:
    name: str
    intervals: list[TextGridInterval]


def parse_srt_timestamp(timestamp: str) -> float:
    match = SRT_TIMESTAMP_RE.match(timestamp.strip())
    if match is None:
        raise ValueError(f"Timestamp SRT invalide : {timestamp}")

    hours, minutes, seconds, milliseconds = (int(part) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds + milliseconds / 1000


def parse_srt(input_path: Path) -> list[TextGridInterval]:
    content = input_path.read_text(encoding="utf-8-sig").strip()
    if not content:
        return []

    intervals = []
    for block in re.split(r"\n\s*\n", content):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 3:
            continue

        time_line = lines[1]
        if "-->" not in time_line:
            raise ValueError(f"Bloc SRT invalide : {block}")

        start, end = [part.strip() for part in time_line.split("-->", maxsplit=1)]
        intervals.append(
            TextGridInterval(
                xmin=parse_srt_timestamp(start),
                xmax=parse_srt_timestamp(end),
                text=" ".join(lines[2:]),
            )
        )
    return intervals


def split_words_uniformly(intervals: list[TextGridInterval]) -> list[TextGridInterval]:
    word_intervals = []
    for interval in intervals:
        words = interval.text.split()
        if not words:
            continue

        word_duration = (interval.xmax - interval.xmin) / len(words)
        for index, word in enumerate(words):
            word_start = interval.xmin + index * word_duration
            word_end = interval.xmax if index == len(words) - 1 else word_start + word_duration
            word_intervals.append(TextGridInterval(word_start, word_end, word))
    return word_intervals


def write_textgrid(tiers: list[TextGridTier], output_path: Path) -> Path:
    all_intervals = [interval for tier in tiers for interval in tier.intervals]
    xmin = min((interval.xmin for interval in all_intervals), default=0)
    xmax = max((interval.xmax for interval in all_intervals), default=0)

    lines = [
        'File type = "ooTextFile"',
        'Object class = "TextGrid"',
        "",
        f"xmin = {_format_seconds(xmin)}",
        f"xmax = {_format_seconds(xmax)}",
        "tiers? <exists>",
        f"size = {len(tiers)}",
        "item []:",
    ]

    for tier_index, tier in enumerate(tiers, start=1):
        lines.extend(_format_tier(tier_index, tier, xmin, xmax))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path


def export_textgrid(input_path: Path, multitier: bool = False) -> Path:
    segments = parse_srt(input_path)
    tiers = [TextGridTier("segments", segments)]

    if multitier:
        tiers.append(TextGridTier("words", split_words_uniformly(segments)))
        ipa_path = input_path.with_name(f"{input_path.stem}.ipa.srt")
        if ipa_path.exists():
            tiers.append(TextGridTier("ipa", parse_srt(ipa_path)))

    return write_textgrid(tiers, input_path.with_suffix(".TextGrid"))


def _format_tier(
    tier_index: int,
    tier: TextGridTier,
    xmin: float,
    xmax: float,
) -> list[str]:
    lines = [
        f"    item [{tier_index}]:",
        '        class = "IntervalTier"',
        f'        name = "{_escape_textgrid_text(tier.name)}"',
        f"        xmin = {_format_seconds(xmin)}",
        f"        xmax = {_format_seconds(xmax)}",
        f"        intervals: size = {len(tier.intervals)}",
    ]

    for interval_index, interval in enumerate(tier.intervals, start=1):
        lines.extend(
            [
                f"        intervals [{interval_index}]:",
                f"            xmin = {_format_seconds(interval.xmin)}",
                f"            xmax = {_format_seconds(interval.xmax)}",
                f'            text = "{_escape_textgrid_text(interval.text)}"',
            ]
        )
    return lines


def _format_seconds(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


def _escape_textgrid_text(text: str) -> str:
    return text.replace('"', '""')
