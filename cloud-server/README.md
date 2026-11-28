---
title: CHIMERA Cloud Voice
sdk: docker
app_port: 7860
---

# CHIMERA Nova — cloud audio engine

This Hugging Face Docker Space runs the original CHIMERA command-line voice engine on the server. The Android app keeps the original CHIMERA interface and anatomy renderer; audio rendering is requested over HTTPS and returned as OGG Vorbis. The phone does not start the local AudioContext/AudioWorklet voice engine.

## Deploy

Upload the four files from this ZIP to the **root** of your Hugging Face Docker Space, replacing the previous versions: `README.md`, `Dockerfile`, `app.py`, and `requirements.txt`. Wait for the Space to finish building, then check `/health`.

No Telegram bot or token is needed.

## Endpoints

- `GET /` — service information.
- `GET /health` — readiness and feature list.
- `GET /catalog` — available modes, voice profiles and creatures.
- `GET /docs` — interactive API documentation.
- `POST /synthesize` — speech from text, Turkish text, or IPA.
- `POST /render/ipa` — render a short IPA phrase.
- `POST /render/play` — render a vowel for Play mode.
- `POST /render/sing` — syllabify lyrics and sing them to a generated melody.
- `POST /render/beatbox` — render a kit hit or a sequencer pattern.
- `POST /render/creature` — render the selected Bestiary creature.

### Speech example

```json
{
  "text": "Hello from CHIMERA Nova",
  "voice": "female",
  "lang": "en",
  "ipa": false
}
```

Voices are `male`, `female`, and `child`. Speech text is limited to 5,000 characters; singing is limited to 350 syllables. Supported Latin-script language choices are `en` and `tr`. Audio responses use `audio/ogg` (OGG Vorbis).

## Server requirements

The Docker image builds the pinned CHIMERA Rust CLI and installs FFmpeg for OGG conversion. Render requests are serialized to avoid simultaneous high-memory engine jobs. The render timeout defaults to 300 seconds.

A successful Docker build verifies that the image can be assembled; it does not, by itself, prove the deployed Space is returning audible audio. After deployment, check `/health` and make a short test request in `/docs`.
