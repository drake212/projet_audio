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
projet-audio ipa data/transcripts/fichier.srt fr
projet-audio textgrid data/transcripts/fichier.srt
projet-audio textgrid data/transcripts/fichier.srt --multitier --prosody
projet-audio textgrid-multicouche data/transcripts/fichier.srt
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

## Export Praat TextGrid multicouche

La commande multicouche crée un fichier Praat avec quatre tiers pour préparer l'analyse
prosodique :

```bash
projet-audio textgrid-multicouche data/transcripts/fichier.srt
```

La même sortie peut aussi être demandée avec la commande `textgrid` :

```bash
projet-audio textgrid data/transcripts/fichier.srt --multitier --prosody
```

Le fichier généré est :

```bash
data/transcripts/fichier.multitier.TextGrid
```

Les tiers produits sont :

- `segments` : un intervalle par segment SRT, avec le texte complet ;
- `words` : découpage naïf des mots, répartis uniformément dans chaque segment ;
- `ipa` : segments IPA si `fichier.ipa.srt` existe, sinon intervalles alignés vides ;
- `prosody` : première annotation automatique des pauses entre segments.

Le découpage en mots est approximatif : il ne fait pas d'alignement acoustique et répartit les mots
sur la durée du segment. Le tier `prosody` détecte seulement les pauses de 0,300 seconde ou plus
dans cette première version ; il ne calcule pas la F0, l'intensité, ni les accents.

Dans Praat, ouvrir le fichier avec `Open > Read from file...`, puis sélectionner le fichier
`.multitier.TextGrid`. Les tiers peuvent ensuite être affichés avec le signal audio correspondant
pour annoter ou corriger la prosodie manuellement.

## Langues prévues

- français : `fr`
- anglais : `en`
- arabe standard : `ar`
- arabe dialectal algérien : commencer avec `ar`, puis évaluer la qualité et ajouter éventuellement une étape de correction.
