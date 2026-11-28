# Contributing

1. Keep Android code compatible with the minimum API level 30.
2. Keep the Rust audio render path allocation-free.
3. Run `cargo fmt --check`, `cargo test`, and `cargo clippy -- -D warnings` before submitting Rust changes.
4. Run the Android debug build before submitting UI or Gradle changes.
5. Do not commit signing keys, passwords, local SDK paths, generated APKs, or user recordings.
6. Keep third-party license notices when importing upstream code or assets.

The current application is an early prototype. Please describe device model, Android version, ABI, and steps to reproduce when reporting audio or installation problems.
