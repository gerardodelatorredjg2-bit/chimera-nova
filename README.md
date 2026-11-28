# Chimera Nova

**Android vocal synthesizer and song creator — 0.1.0 Alpha**

Chimera Nova is a mobile-first project for experimenting with synthetic voices, singing, MIDI songs and real-time audio. The initial repository foundation contains an Android application shell, a small Rust DSP core, and CI workflows for ARMv7 and ARM64.

## Project status

This is the first development scaffold, not a finished voice synthesizer and not a released APK.

- [x] Android application structure (Kotlin, minimum Android 11 / API 30)
- [x] Initial pitch and volume controls with a short harmonic test tone
- [x] Rust core crate with a C-compatible rendering entry point
- [x] Android CI build configured for `armeabi-v7a` and `arm64-v8a`
- [ ] Connect the Rust audio core to Kotlin through JNI
- [ ] Port and integrate the upstream CHIMERA vocal engine
- [ ] Spanish phoneme and pronunciation pipeline
- [ ] MIDI import, piano roll and lyrics editor
- [ ] Singing engine: note timing, pitch curves, vibrato and voice parameters
- [ ] Song library, export and audio recording

The current Android button plays a short harmonic **test tone**. It does not yet speak words or sing lyrics.

## Modules

| Path | Purpose |
| --- | --- |
| `app/` | Android application and UI |
| `core/` | Rust audio/DSP core |
| `docs/` | Architecture and development roadmap |
| `.github/workflows/` | Automated Rust checks and Android builds |

## Build

Requirements: JDK 17, Android SDK 35, Android NDK 27.2.12479018, Gradle 8.9, and Rust stable with the Android targets.

The CI workflow installs the Android SDK/NDK and Rust targets, builds the Rust shared library for both Android ABIs, then runs the Android Gradle build.

For a local Android build, open this project in Android Studio with the Android SDK installed. Build the Rust library first:

```bash
cargo install cargo-ndk
rustup target add armv7-linux-androideabi aarch64-linux-android
cargo ndk -t armeabi-v7a -t arm64-v8a -o app/src/main/jniLibs --platform 30 build --release --manifest-path core/Cargo.toml
gradle assembleDebug
```

The debug APK is produced at `app/build/outputs/apk/debug/app-debug.apk`.

## Upstream project

The original project being used as a technical reference is [jamesondh/chimera-vocal-synth](https://github.com/jamesondh/chimera-vocal-synth). Its engine has **not yet been copied or ported into this repository**. That work must preserve the upstream license and notices and will be handled as a separate integration milestone.

## License

This repository is licensed under the MIT License. Third-party code added later may have its own license and notices.
