# Audio Fixtures Layout (Lab 02 WP-4, Scope A)

This directory holds the audio fixture manifest for Lab 02.

- `manifest.json` uses schema `lab02-wp4-audio-manifest-v1`.
- Each entry in `files` is an object with:
  - `path`: file path relative to this directory
  - `sha256`: hex SHA-256 digest of the file contents
  - `bytes`: exact file size in bytes
- Bulky audio files stay untracked when added; their `sha256` values and byte counts are committed in `manifest.json`.
- In Scope A, `files` is intentionally empty because no caller audio exists yet. Scope B adds caller audio made with the picked TTS engine.
