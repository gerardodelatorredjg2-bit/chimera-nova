# Roadmap

## 0.1.0 Alpha — foundation

- [x] Create Android application shell.
- [x] Set minimum Android version to 11 (API 30).
- [x] Configure ARMv7 and ARM64 packaging.
- [x] Add Rust DSP crate and sample renderer.
- [x] Add CI checks and Android debug APK build.
- [ ] Run a successful CI build and inspect the APK on a physical phone.

## 0.2.0 — connect the native engine

- [ ] Add JNI bridge and Kotlin engine wrapper.
- [ ] Remove the temporary Kotlin test tone after native playback is stable.
- [ ] Add audio buffer-size and latency settings.
- [ ] Measure CPU and memory on low-end ARMv7 hardware.

## 0.3.0 — voice and singing

- [ ] Integrate and adapt the upstream CHIMERA engine, preserving its license.
- [ ] Implement Spanish text normalization and phoneme conversion.
- [ ] Add sustained vowels, consonant transitions, pitch curves and vibrato.
- [ ] Add voice presets and timbre controls.

## 0.4.0 — song studio

- [ ] MIDI import and note-track editor.
- [ ] Lyrics aligned to notes.
- [ ] Tempo, key and time-signature controls.
- [ ] Local project and song library.
- [ ] WAV export and project backup.

## Release goals

- Test installation and audio playback on both 32-bit ARMv7 and 64-bit ARM64 devices.
- Verify no audio underruns during sustained playback.
- Document actual memory and CPU measurements before publishing performance claims.
