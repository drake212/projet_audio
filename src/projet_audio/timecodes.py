def seconds_to_srt_time(seconds: float) -> str:
    """Convertit des secondes en timecode SRT: HH:MM:SS,mmm."""
    if seconds < 0:
        raise ValueError("seconds must be positive")

    milliseconds = round(seconds * 1000)
    hours = milliseconds // 3_600_000
    milliseconds %= 3_600_000
    minutes = milliseconds // 60_000
    milliseconds %= 60_000
    secs = milliseconds // 1000
    millis = milliseconds % 1000
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def seconds_to_txt_time(seconds: float) -> str:
    """Convertit des secondes en format lisible: HH:MM:SS."""
    if seconds < 0:
        raise ValueError("seconds must be positive")

    total = int(seconds)
    hours = total // 3600
    minutes = (total % 3600) // 60
    secs = total % 60
    return f"{hours:02}:{minutes:02}:{secs:02}"
