from pathlib import Path

import typer
from rich import print

from projet_audio.audio_tools import normalize_to_wav, split_by_duration
from projet_audio.config import AUDIO_DIR, SEGMENTS_DIR, SUPPORTED_LANGUAGES, TRANSCRIPTS_DIR
from projet_audio.ipa import convert_transcript_file, export_ipa_outputs
from projet_audio.textgrid import export_textgrid
from projet_audio.transcriber import transcribe_file
from projet_audio.youtube import download_audio
from projet_audio.youtube_subtitles import (
    choose_best_subtitle,
    convert_subtitles_to_outputs,
    download_youtube_subtitles,
    list_youtube_subtitles,
)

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
    prefer_youtube_subtitles: bool = typer.Option(
        False,
        "--prefer-youtube-subtitles",
        help="Utilise les sous-titres YouTube existants avant Whisper.",
    ),
    youtube_subtitles_only: bool = typer.Option(
        False,
        "--youtube-subtitles-only",
        help="Échoue si aucun sous-titre YouTube n'est disponible.",
    ),
):
    """Télécharge, prépare puis transcrit une URL YouTube."""
    if language not in SUPPORTED_LANGUAGES:
        raise typer.BadParameter("Langue supportée : fr, en, ar")

    if prefer_youtube_subtitles or youtube_subtitles_only:
        try:
            info = list_youtube_subtitles(url)
            choice = choose_best_subtitle(info, language)
            if choice is not None:
                vtt_path = download_youtube_subtitles(
                    url,
                    choice.language,
                    TRANSCRIPTS_DIR,
                    automatic=choice.automatic,
                )
                if vtt_path is not None:
                    segments = convert_subtitles_to_outputs(
                        vtt_path,
                        TRANSCRIPTS_DIR / vtt_path.name.removesuffix(f".{choice.language}.vtt"),
                    )
                    if write_ipa:
                        export_ipa_outputs(
                            segments,
                            TRANSCRIPTS_DIR,
                            language,
                            vtt_path.name.removesuffix(f".{choice.language}.vtt"),
                        )
                    kind = "automatiques" if choice.automatic else "manuels"
                    print(
                        f"[green]{len(segments)} segment(s) exporté(s) "
                        f"depuis les sous-titres YouTube {kind}.[/green]"
                    )
                    return
        except Exception as error:
            if youtube_subtitles_only:
                print(f"[red]Sous-titres YouTube indisponibles :[/red] {error}")
                raise typer.Exit(1) from error
            print(f"[yellow]Sous-titres YouTube indisponibles, fallback Whisper :[/yellow] {error}")

        if youtube_subtitles_only:
            print("[red]Aucun sous-titre YouTube disponible pour cette langue.[/red]")
            raise typer.Exit(1)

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
):
    """Exporte un fichier SRT en TextGrid Praat."""
    output_path = export_textgrid(input_file, multitier)
    print(f"[green]TextGrid créé :[/green] {output_path}")
