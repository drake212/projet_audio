import re
from dataclasses import dataclass
from pathlib import Path


SRT_TIMESTAMP_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})$")
WORD_RE = re.compile(r"\w+(?:['’]\w+)*", re.UNICODE)
DEFAULT_PAUSE_THRESHOLD = 0.300


@dataclass(frozen=True)
class TextGridInterval:
    xmin: float
    xmax: float
    text: str


@dataclass(frozen=True)
class TextGridTier:
    name: str
    intervals: list[TextGridInterval]


Segment = TextGridInterval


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


def split_words_uniformly(
    segment: TextGridInterval | list[TextGridInterval],
) -> list[TextGridInterval]:
    if isinstance(segment, list):
        return split_all_words_uniformly(segment)

    words = WORD_RE.findall(segment.text)
    if not words:
        return []

    word_duration = (segment.xmax - segment.xmin) / len(words)
    word_intervals = []
    for index, word in enumerate(words):
        word_start = segment.xmin + index * word_duration
        word_end = segment.xmax if index == len(words) - 1 else word_start + word_duration
        word_intervals.append(TextGridInterval(word_start, word_end, word))
    return word_intervals


def split_all_words_uniformly(intervals: list[TextGridInterval]) -> list[TextGridInterval]:
    word_intervals = []
    for interval in intervals:
        word_intervals.extend(split_words_uniformly(interval))
    return word_intervals


def build_segments_tier(segments: list[TextGridInterval]) -> TextGridTier:
    return TextGridTier("segments", segments)


def build_words_tier(segments: list[TextGridInterval]) -> TextGridTier:
    return TextGridTier("words", split_all_words_uniformly(segments))


def build_ipa_tier(
    segments: list[TextGridInterval],
    ipa_segments: list[TextGridInterval] | None = None,
) -> TextGridTier:
    if ipa_segments is not None:
        return TextGridTier("ipa", ipa_segments)
    return TextGridTier(
        "ipa",
        [
            TextGridInterval(segment.xmin, segment.xmax, "")
            for segment in segments
        ],
    )


def build_prosody_tier(
    segments: list[TextGridInterval],
    pause_threshold: float = DEFAULT_PAUSE_THRESHOLD,
) -> TextGridTier:
    if not segments:
        return TextGridTier("prosody", [])

    sorted_segments = sorted(segments, key=lambda segment: (segment.xmin, segment.xmax))
    intervals = []
    cursor = sorted_segments[0].xmin
    grid_end = max(segment.xmax for segment in sorted_segments)

    for segment in sorted_segments:
        if segment.xmin > cursor:
            label = "pause" if segment.xmin - cursor >= pause_threshold else ""
            intervals.append(TextGridInterval(cursor, segment.xmin, label))
        if segment.xmax > cursor:
            intervals.append(TextGridInterval(max(cursor, segment.xmin), segment.xmax, ""))
            cursor = segment.xmax

    if cursor < grid_end:
        intervals.append(TextGridInterval(cursor, grid_end, ""))

    return TextGridTier("prosody", intervals)


def write_textgrid(
    tiers: list[TextGridTier],
    output_path: Path,
    xmin: float | None = None,
    xmax: float | None = None,
) -> Path:
    all_intervals = [interval for tier in tiers for interval in tier.intervals]
    xmin = xmin if xmin is not None else min((interval.xmin for interval in all_intervals), default=0)
    xmax = xmax if xmax is not None else max((interval.xmax for interval in all_intervals), default=0)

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


def export_textgrid(
    input_path: Path,
    multitier: bool = False,
    prosody: bool = False,
    language: str | None = None,
) -> Path:
    segments = parse_srt(input_path)
    tiers = [build_segments_tier(segments)]

    if multitier:
        tiers.append(build_words_tier(segments))
        tiers.append(build_ipa_tier(segments, _load_ipa_segments(input_path, segments, language)))
    if prosody:
        tiers.append(build_prosody_tier(segments))

    output_path = _output_path_for(input_path, multitier=multitier, prosody=prosody)
    return write_textgrid(tiers, output_path)


def export_multitier_textgrid(
    input_path: Path,
    language: str | None = None,
) -> Path:
    return export_textgrid(input_path, multitier=True, prosody=True, language=language)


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


def _load_ipa_segments(
    input_path: Path,
    segments: list[TextGridInterval],
    language: str | None,
) -> list[TextGridInterval] | None:
    ipa_path = input_path.with_name(f"{input_path.stem}.ipa.srt")
    if ipa_path.exists():
        return parse_srt(ipa_path)
    if language is None:
        return None

    try:
        from projet_audio.ipa import text_to_ipa

        return [
            TextGridInterval(
                segment.xmin,
                segment.xmax,
                text_to_ipa(segment.text.strip(), language) if segment.text.strip() else "",
            )
            for segment in segments
        ]
    except Exception:
        return None


def _output_path_for(input_path: Path, multitier: bool, prosody: bool) -> Path:
    if multitier or prosody:
        return input_path.with_name(f"{input_path.stem}.multitier.TextGrid")
    return input_path.with_suffix(".TextGrid")
