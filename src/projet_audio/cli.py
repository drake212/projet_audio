from pathlib import Path

import typer
from rich import print

from projet_audio.audio_tools import normalize_to_wav, split_by_duration
from projet_audio.config import AUDIO_DIR, SEGMENTS_DIR, SUPPORTED_LANGUAGES, TRANSCRIPTS_DIR
from projet_audio.ipa import convert_transcript_file, export_ipa_outputs
from projet_audio.textgrid import export_multitier_textgrid, export_textgrid
from projet_audio.transcriber import transcribe_file
from projet_audio.youtube import download_audio

app = typer.Typer(help="Transcription audio locale avec horodatage.")


@app.command()
def download(url: str):
    """Télécharge l'audio d'une URL YouTube."""
    path = download_audio(url, AUDIO_DIR)
    print(f"[green]Audio téléchargé :[/green] {path}")


@app.command()
def prepare(input_file: Path):
    """Convertit un fichier audio en WAV mono 16 kHz."""
    output = AUDIO_DIR / f"{input_file.stem}.wav"
    normalize_to_wav(input_file, output)
    print(f"[green]Fichier préparé :[/green] {output}")


@app.command()
def split(input_file: Path, max_minutes: int = 20):
    """Découpe un fichier audio en segments de durée fixe."""
    files = split_by_duration(input_file, SEGMENTS_DIR / input_file.stem, max_minutes=max_minutes)
    print(f"[green]{len(files)} segment(s) créé(s).[/green]")
    for file in files:
        print(file)


@app.command()
def transcribe(
    input_file: Path,
    language: str | None = typer.Option(None, help="fr, en ou ar"),
    model_size: str = typer.Option("small", help="tiny, base, small, medium, large-v3"),
    device: str = typer.Option("cpu", help="cpu ou cuda"),
):
    """Transcrit un fichier audio et exporte TXT/SRT/JSON."""
    if language is not None and language not in SUPPORTED_LANGUAGES:
        raise typer.BadParameter("Langue supportée : fr, en, ar")
    segments = transcribe_file(input_file, TRANSCRIPTS_DIR, language, model_size, device)
    print(f"[green]{len(segments)} segment(s) transcrit(s).[/green]")


@app.command()
def process(
    url: str,
    language: str,
    model_size: str = typer.Option("small", help="tiny, base, small, medium, large-v3"),
    device: str = typer.Option("cpu", help="cpu ou cuda"),
    write_ipa: bool = typer.Option(False, "--ipa", help="Exporte aussi une version IPA."),
):
    """Télécharge, prépare puis transcrit une URL YouTube."""
    if language not in SUPPORTED_LANGUAGES:
        raise typer.BadParameter("Langue supportée : fr, en, ar")

    audio_path = download_audio(url, AUDIO_DIR)
    wav_path = AUDIO_DIR / f"{audio_path.stem}.wav"
    normalize_to_wav(audio_path, wav_path)
    segments = transcribe_file(wav_path, TRANSCRIPTS_DIR, language, model_size, device)
    if write_ipa:
        export_ipa_outputs(segments, TRANSCRIPTS_DIR, language, wav_path.stem)
    print(f"[green]{len(segments)} segment(s) transcrit(s).[/green]")


@app.command()
def ipa(
    input_file: Path,
    language: str,
    output_file: Path | None = typer.Option(None, "--output", "-o", help="Chemin du fichier IPA."),
):
    """Convertit un transcript TXT/SRT/JSON en alphabet phonétique international."""
    if language not in SUPPORTED_LANGUAGES:
        raise typer.BadParameter("Langue supportée : fr, en, ar")

    output_path = convert_transcript_file(input_file, language, output_file)
    print(f"[green]Fichier IPA créé :[/green] {output_path}")


@app.command()
def textgrid(
    input_file: Path,
    multitier: bool = typer.Option(False, "--multitier", help="Ajoute les tiers words et ipa."),
    prosody: bool = typer.Option(False, "--prosody", help="Ajoute un tier prosody avec pauses."),
    language: str | None = typer.Option(
        None,
        "--language",
        "-l",
        help="Langue IPA à tenter si aucun fichier .ipa.srt n'existe.",
    ),
):
    """Exporte un fichier SRT en TextGrid Praat."""
    if language is not None and language not in SUPPORTED_LANGUAGES:
        raise typer.BadParameter("Langue supportée : fr, en, ar")

    output_path = export_textgrid(input_file, multitier, prosody, language)
    print(f"[green]TextGrid créé :[/green] {output_path}")


@app.command("textgrid-multicouche")
def textgrid_multicouche(
    input_file: Path,
    language: str | None = typer.Option(
        None,
        "--language",
        "-l",
        help="Langue IPA à tenter si aucun fichier .ipa.srt n'existe.",
    ),
):
    """Exporte un TextGrid Praat multicouche avec segments, words, ipa et prosody."""
    if language is not None and language not in SUPPORTED_LANGUAGES:
        raise typer.BadParameter("Langue supportée : fr, en, ar")

    output_path = export_multitier_textgrid(input_file, language)
    print(f"[green]TextGrid créé :[/green] {output_path}")
