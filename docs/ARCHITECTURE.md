# Architecture

## Repository layout

- **Android UI:** Kotlin Activity and native Android widgets. The current screen exposes pitch and volume controls.
- **Temporary Android audio:** `TonePlayer` produces a brief harmonic reference tone with Android `AudioTrack`. It is a UI smoke test, not the physical voice engine.
- **Vendored voice engine:** `third_party/chimera-vocal-synth/crates/chimera` contains the upstream physical-model voice engine, anatomy/airway simulation, phonetics planners and embedded data. The original MIT notice is preserved beside it.
- **Native C ABI:** `core/` wraps the upstream `Engine` with opaque-handle functions for create, destroy, render, pitch and gate controls.
- **Android packaging:** CI compiles the Rust shared library for `armeabi-v7a` and `arm64-v8a` and packages it into the APK.
- **JNI integration:** not implemented yet. The Kotlin screen does not call the native C ABI until this layer is added.

## Native interface

The exported functions are declared in `core/include/chimera_core.h`. Engine construction allocates memory and must happen away from the real-time audio callback. Rendering uses a caller-owned output buffer. The same engine handle must not be accessed concurrently without host-side synchronization.

## Audio thread rules

The upstream engine is designed to avoid allocations while rendering after initialization. The Android audio callback must avoid locks, blocking I/O, logging, and heap allocation. Create and destroy voice engines on a control thread, not the callback thread.

## Planned voice pipeline

1. Song events and lyrics.
2. Text normalization and language-specific phoneme conversion (Spanish is the first mobile-language goal).
3. Phoneme duration and pitch scheduling.
4. Vocal source and simulated vocal-tract rendering.
5. Vibrato, expression, breath and timbre controls.
6. Audio output, recording and WAV export.

The current Android test tone is temporary and must be replaced only after JNI playback works reliably.
