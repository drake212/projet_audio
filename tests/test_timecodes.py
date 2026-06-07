import pytest

from projet_audio.timecodes import seconds_to_srt_time, seconds_to_txt_time


def test_seconds_to_srt_time():
    assert seconds_to_srt_time(0) == "00:00:00,000"
    assert seconds_to_srt_time(1.234) == "00:00:01,234"
    assert seconds_to_srt_time(3661.5) == "01:01:01,500"


def test_seconds_to_txt_time():
    assert seconds_to_txt_time(0) == "00:00:00"
    assert seconds_to_txt_time(61.9) == "00:01:01"
    assert seconds_to_txt_time(3661) == "01:01:01"


def test_negative_time_raises():
    with pytest.raises(ValueError):
        seconds_to_srt_time(-1)
