# Architecture

## Current repository layout

- **Android UI:** Kotlin Activity and native Android widgets. The UI includes a pitch slider, volume slider, play and stop controls.
- **Android test audio:** `TonePlayer` produces a brief harmonic reference tone with Android `AudioTrack`.
- **Rust core:** `core/` contains a dependency-free DSP crate. It exports a C ABI renderer and builds as both an `rlib` and Android shared library.
- **Native integration:** the shared library is built and packaged by CI for `armeabi-v7a` and `arm64-v8a`. Kotlin does not call the Rust library yet; JNI bindings are a follow-up task.

## Audio thread rules

The Rust sample renderer accepts a caller-owned output buffer and does not allocate while rendering. Future audio callbacks must avoid locks, blocking I/O, logging, and heap allocation in the real-time path.

## Planned voice pipeline

1. Song events and lyrics.
2. Text normalization and language-specific phoneme conversion (Spanish first).
3. Phoneme duration and pitch scheduling.
4. Voice source generation and formant filtering.
5. Vibrato, expression, breath and timbre controls.
6. Mixer, output routing and WAV export.

The first harmonic renderer is only a smoke test. It must not be mistaken for the complete CHIMERA vocal engine.
