# Chimera Nova

**CHIMERA for Android — offline 2D edition**

Chimera Nova packages the original [CHIMERA vocal synthesizer](https://github.com/jamesondh/chimera-vocal-synth) inside an Android application. The Android build downloads a pinned upstream revision, builds its complete React interface and Rust/WebAssembly voice engine, and bundles the generated site and all runtime data into the APK.

## Included in the Android app

- **Play:** interactive 2D vocal-tract view, articulators, pitch, voice and audio controls.
- **Speak:** the original speech interface and phonetic controls.
- **Sing:** lyrics, note/pitch editing and the original tune library.
- **Beatbox:** pads and step-sequencer controls.
- **Bestiary:** the original modeled creature voices.
- **Offline engine:** Rust compiled to WebAssembly, AudioWorklet audio processing, phonetics tables, dictionaries, fonts and other static data are packaged locally.

The Android edition uses the original **2D canvas anatomy view**. The 3D head and 3D duet route are removed from the Android build. The main app is served by Android WebViewAssetLoader from a local HTTPS origin so WebAssembly and AudioWorklet can run without a hosted website. The manifest does not request the Android Internet permission.

## Build

The GitHub Actions workflow downloads the upstream source at the pinned revision below, then runs its normal Bun/Vite/WASM build and copies the complete dist output into app/src/main/assets/ before Gradle builds the APK.

Upstream revision: 720b2412a8bd7bef329e9a6408f6fde0c2cab8b7

The resulting debug APK is uploaded as the workflow artifact **chimera-nova-offline-2d-apk**. It is a single WebAssembly-based APK for Android 11 / API 30 and newer; it does not need separate ARMv7 and ARM64 native engine binaries.

## Notes

- This is an Android packaging of the upstream CHIMERA app, not a rewrite of its synthesis engine.
- The available voice modes and languages follow the pinned upstream project. This build does not add Spanish phoneme support or a separate DAW/song sequencer beyond the features in the upstream application.
- Audio synthesis runs locally. Android System WebView must be installed and reasonably up to date.
- The MIT license and upstream attribution are retained. Upstream source: [jamesondh/chimera-vocal-synth](https://github.com/jamesondh/chimera-vocal-synth).

## Repository modules

| Path | Purpose |
| --- | --- |
| app/ | Android WebView shell and bundled offline web application |
| core/ | Native Rust C-ABI integration layer retained for future JNI integration |
| third_party/chimera-vocal-synth/ | Vendored upstream Rust voice-engine runtime |
| .github/workflows/ | Automated upstream web/WASM packaging and Android APK build |

## License

Chimera Nova is MIT-licensed. The original CHIMERA source and its dependencies retain their respective licenses and notices.