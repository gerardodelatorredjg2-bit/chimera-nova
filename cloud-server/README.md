---
title: CHIMERA Cloud Voice
sdk: docker
app_port: 7860
---

# CHIMERA Cloud Voice

Docker Space that builds the CHIMERA CLI and serves compressed OGG audio generation. No Telegram bot/token is needed.

Endpoints: GET /, GET /health, GET /catalog, GET /docs, POST /synthesize, POST /render/sing, POST /render/beatbox, POST /render/creature.
Request: {"text":"Hello from CHIMERA Cloud","voice":"female"}. Voices: female, male, child. Limit: 5,000 characters per text request. Requests are serialized to reduce server load.

Audio is compressed to OGG Vorbis to reduce download size. After deployment, check /health and test /docs; a successful Docker build alone does not verify audible output.
