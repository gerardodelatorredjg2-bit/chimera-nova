---
title: CHIMERA Cloud Voice
sdk: docker
app_port: 7860
---

# CHIMERA Cloud Voice

Docker Space that builds the CHIMERA CLI and serves WAV synthesis. No Telegram bot/token is needed.

Endpoints: GET /, GET /health, GET /docs, POST /synthesize.
Request: {"text":"Hello from CHIMERA Cloud","voice":"female"}. Voices: female, male, child. Limit: 300 characters. Requests are serialized to reduce server load.

After build, check /health and test /docs. Docker build alone does not verify audible audio.
