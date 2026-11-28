CHIMERA CLOUD VOICE — HUGGING FACE

1. Create a Space. Select Docker SDK and CPU hardware.
2. Upload this folder's contents into the Space root. Dockerfile must be at root.
3. Wait for image build and Space to reach Running.
4. Open /health; expect status=ok and engine_available=true.
5. Open /docs and execute POST /synthesize using:
   {"text":"Hello, CHIMERA Cloud Voice.","voice":"female"}
6. Download and play the WAV response. This verifies real voice output.

No Telegram bot, tokens, or API hash are required. Public Space means public API; do not send private text.
