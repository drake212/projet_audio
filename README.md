# projet_audio

Application Python locale pour Linux permettant de convertir des fichiers audio en texte horodaté.

## Objectifs du MVP

- télécharger l'audio depuis une URL YouTube ;
- convertir l'audio en WAV mono 16 kHz ;
- découper les fichiers longs en segments ;
- transcrire avec horodatage ;
- exporter en TXT, SRT et JSON ;
- convertir les transcriptions en alphabet phonétique international (IPA).

## Installation Linux

```bash
sudo apt update
sudo apt install ffmpeg espeak-ng python3-venv
cd projet_audio
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Commandes

```bash
projet-audio download "URL_YOUTUBE"
projet-audio prepare data/audio/fichier.m4a
projet-audio split data/audio/fichier.wav --max-minutes 20
projet-audio transcribe data/audio/fichier.wav --language fr
projet-audio process "URL_YOUTUBE" fr --ipa
projet-audio process "URL_YOUTUBE" fr --prefer-youtube-subtitles
projet-audio ipa data/transcripts/fichier.srt fr
projet-audio textgrid data/transcripts/fichier.srt
projet-audio textgrid data/transcripts/fichier.srt --multitier
pytest
```

La commande `textgrid` simple crée un fichier Praat avec un tier `segments` :

```bash
projet-audio textgrid data/transcripts/fichier.srt
```

Le fichier généré est :

```bash
data/transcripts/fichier.TextGrid
```

La commande multicouche ajoute un tier `words` avec un découpage naïf des mots. Si un fichier
`fichier.ipa.srt` existe au même endroit, elle ajoute aussi un tier `ipa` :

```bash
projet-audio textgrid data/transcripts/fichier.srt --multitier
```

Dans Praat, ouvrir le fichier avec `Open > Read from file...`, puis sélectionner le fichier
`.TextGrid`.

## Utiliser les sous-titres YouTube existants

La commande `process` peut utiliser les sous-titres déjà fournis par YouTube avant de lancer
Faster-Whisper :

```bash
projet-audio process "URL_YOUTUBE" fr --prefer-youtube-subtitles
```

Avec cette option, l'application cherche d'abord des sous-titres manuels dans la langue demandée,
puis des sous-titres automatiques YouTube dans cette même langue. Si elle en trouve, elle les
télécharge en WebVTT, les convertit en segments internes, puis exporte les mêmes fichiers
TXT, SRT et JSON que la transcription Whisper dans `data/transcripts/`. Faster-Whisper n'est alors
pas lancé.

Si aucun sous-titre n'est disponible pour la langue exacte (`fr`, `en` ou `ar`), le pipeline
continue normalement avec le téléchargement audio, la préparation WAV, puis la transcription
Whisper.

Pour imposer l'utilisation des sous-titres YouTube et échouer quand ils sont absents :

```bash
projet-audio process "URL_YOUTUBE" en --youtube-subtitles-only
```

Les sous-titres YouTube ont une qualité variable, surtout en automatique. Leur disponibilité dépend
de la vidéo et des langues publiées par YouTube. Pour l'arabe dialectal algérien, utiliser `ar`
comme langue YouTube.

## Langues prévues

- français : `fr`
- anglais : `en`
- arabe standard : `ar`
- arabe dialectal algérien : commencer avec `ar`, puis évaluer la qualité et ajouter éventuellement une étape de correction.
