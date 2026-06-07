import subprocess
from pathlib import Path


def run_command(command: list[str]) -> None:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(command)}\n{result.stderr}")


def normalize_to_wav(input_path: Path, output_path: Path) -> Path:
    """Convertit un fichier audio en WAV mono 16 kHz adapté à la transcription."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    run_command([
        "ffmpeg", "-y",
        "-i", str(input_path),
        "-ac", "1",
        "-ar", "16000",
        str(output_path),
    ])
    return output_path


def split_by_duration(input_path: Path, output_dir: Path, max_minutes: int = 20) -> list[Path]:
    """Découpe un audio en segments de durée fixe avec ffmpeg."""
    output_dir.mkdir(parents=True, exist_ok=True)
    segment_seconds = max_minutes * 60
    pattern = output_dir / f"{input_path.stem}_%03d.wav"
    run_command([
        "ffmpeg", "-y",
        "-i", str(input_path),
        "-f", "segment",
        "-segment_time", str(segment_seconds),
        "-c", "copy",
        str(pattern),
    ])
    return sorted(output_dir.glob(f"{input_path.stem}_*.wav"))
