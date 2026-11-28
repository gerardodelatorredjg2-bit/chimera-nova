# Roadmap

## 0.1.0 Alpha — native foundation

- [x] Create Android application shell.
- [x] Set minimum Android version to 11 (API 30).
- [x] Configure ARMv7 and ARM64 packaging.
- [x] Vendor the upstream CHIMERA runtime voice-engine crate and phonetics data.
- [x] Preserve upstream MIT copyright and license.
- [x] Add a C ABI for native engine creation, rendering, pitch and gate controls.
- [x] Add Rust checks and Android build workflows.
- [ ] Complete a successful ARMv7 + ARM64 Android CI build and inspect the APK.
- [ ] Install and test on a physical Android phone.

## 0.2.0 — connect Android audio

- [ ] Add JNI bridge and Kotlin native-engine wrapper.
- [ ] Route audio playback through the physical-model voice engine.
- [ ] Remove the temporary Kotlin test tone after native playback is stable.
- [ ] Add audio buffer-size and latency settings.
- [ ] Measure CPU, memory and underruns on ARMv7 hardware.

## 0.3.0 — Spanish voice and singing

- [ ] Implement Spanish text normalization and phoneme conversion.
- [ ] Add a voice/speech input editor.
- [ ] Add sustained vowels, consonant transitions, pitch curves and vibrato.
- [ ] Add voice presets and breath/timbre controls.
- [ ] Verify sung syllables against the phonetics and singer planner.

## 0.4.0 — song studio

- [ ] MIDI import and note-track editor.
- [ ] Lyrics aligned to notes.
- [ ] Tempo, key and time-signature controls.
- [ ] Local project and song library.
- [ ] WAV export and project backup.

## Release goals

- Test installation and playback on both 32-bit ARMv7 and 64-bit ARM64 devices.
- Verify no audio underruns during sustained playback.
- Document measured CPU and memory values before publishing performance claims.
