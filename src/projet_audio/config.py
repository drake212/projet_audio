from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
AUDIO_DIR = DATA_DIR / "audio"
SEGMENTS_DIR = DATA_DIR / "segments"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"

SUPPORTED_LANGUAGES = {"fr", "en", "ar"}
