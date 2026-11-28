# Chimera Nova

**Android vocal synthesizer and song creator — 0.1.0 Alpha**

Chimera Nova is an Android-focused project for synthetic voices, singing, MIDI songs and real-time audio. The repository now contains an Android application shell, the original CHIMERA physical-model voice-engine library (runtime crate only), a Rust C-ABI layer, and CI workflows targeting ARMv7 and ARM64.

## Current status

This is an early development build, not a finished singing application and not yet a released APK.

- [x] Android application shell (Kotlin, minimum Android 11 / API 30)
- [x] Pitch and volume controls plus a short harmonic test tone
- [x] Vendor the upstream CHIMERA Rust voice-engine runtime and phonetics tables
- [x] Preserve the upstream MIT license and source attribution
- [x] Rust C ABI for creating, controlling, rendering and destroying a CHIMERA voice engine
- [x] CI workflows for Rust checks and ARMv7 / ARM64 Android builds
- [ ] JNI bridge from Kotlin to the native C ABI
- [ ] Route Android playback through the physical voice engine
- [ ] Spanish text-to-phoneme and pronunciation pipeline
- [ ] MIDI import, piano roll and lyrics editor
- [ ] Song library, recording and audio export

**Important:** the current Android play button still uses a short harmonic test tone. The imported physical voice engine is compiled as a native library, but Kotlin does not call it until the JNI bridge is completed.

## Modules

| Path | Purpose |
| --- | --- |
| `app/` | Android app and initial UI |
| `core/` | Rust C ABI and native engine integration layer |
| `third_party/chimera-vocal-synth/` | License-preserved upstream CHIMERA runtime crate |
| `docs/` | Architecture and development roadmap |
| `.github/workflows/` | Automated Rust checks and Android builds |

## Build

Requirements: JDK 17, Android SDK 35, Android NDK 27.2.12479018, Gradle 8.9, and Rust stable with the Android targets.

CI installs the Android SDK/NDK and Rust targets, builds the native Rust library for `armeabi-v7a` and `arm64-v8a`, then runs the Android Gradle build. A successful workflow uploads `app-debug.apk` as the artifact `chimera-nova-debug-apk`.

For a local build, open the project in Android Studio or use Gradle 8.9 from the command line. Build the native libraries first:

```bash
cargo install cargo-ndk
rustup target add armv7-linux-androideabi aarch64-linux-android
cargo ndk -t armeabi-v7a -t arm64-v8a -o app/src/main/jniLibs --platform 30 build --release --manifest-path core/Cargo.toml
gradle assembleDebug
```

The debug APK is produced at `app/build/outputs/apk/debug/app-debug.apk`.

## Upstream engine

The runtime Rust crate is vendored from [jamesondh/chimera-vocal-synth](https://github.com/jamesondh/chimera-vocal-synth), source revision `720b2412a8bd7bef329e9a6408f6fde0c2cab8b7`. Its source and MIT notice are preserved under `third_party/chimera-vocal-synth/`.

The import includes the voice engine and embedded phonetics data. It does not include the upstream CLI, desktop plugin, browser UI, WASM wrapper, examples or upstream test suite. See [the upstream notice](third_party/chimera-vocal-synth/UPSTREAM.md).

## License

The Chimera Nova code is MIT-licensed. The vendored upstream engine remains covered by its original MIT notice and copyright.
