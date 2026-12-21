"""Deterministic local audio placeholder files, manifests, and FileTTS adapter.

Stdlib only (wave, math, hashlib, json). No audio hardware, no network, no subprocesses.
"""
import hashlib
import json
import math
import os
import wave

from adapter_interfaces import TTSAdapter
from adapters import AdapterError, FakeTTS

MANIFEST_SCHEMA = "lab02-wp4-audio-manifest-v1"
SAMPLE_RATE = 8000
SAMPLE_WIDTH = 1  # 8-bit unsigned PCM
CHANNELS = 1


def write_placeholder_wav(path, text, lang="en"):
    """Write a deterministic 8 kHz, 8-bit, mono PCM WAV placeholder tone."""
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)

    duration_ms = max(100, min(3000, 60 * len(text)))
    n_samples = int(SAMPLE_RATE * duration_ms / 1000)
    freq = 300 + (sum(ord(ch) for ch in text) % 200)
    two_pi_f = 2.0 * math.pi * freq

    frames = bytearray(n_samples)
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        frames[i] = 128 + int(40 * math.sin(two_pi_f * t))

    with wave.open(path, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(frames))
    return path


def sha256_file(path):
    """Return the hex sha256 digest of a local file."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(folder, rel_paths):
    """Build a manifest dict for rel_paths relative to folder."""
    entries = []
    for rel in sorted(rel_paths):
        full = os.path.join(folder, rel)
        entries.append({
            "path": rel.replace(os.sep, "/"),
            "sha256": sha256_file(full),
            "bytes": os.path.getsize(full),
        })
    return {
        "schema": MANIFEST_SCHEMA,
        "files": entries,
    }


def check_manifest(manifest_path):
    """Validate an audio manifest file and every file entry it lists.

    Returns {"ok": bool, "checked": int, "problems": [...]}.
    """
    problems = []
    try:
        with open(manifest_path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        return {"ok": False, "checked": 0, "problems": ["cannot read manifest: %s" % exc]}

    if not isinstance(data, dict):
        return {"ok": False, "checked": 0, "problems": ["manifest root must be a JSON object"]}

    if data.get("schema") != MANIFEST_SCHEMA:
        problems.append("unexpected schema %r, expected %r" % (data.get("schema"), MANIFEST_SCHEMA))

    files = data.get("files")
    if not isinstance(files, list):
        problems.append("'files' must be a list")
        return {"ok": False, "checked": 0, "problems": problems}

    base_dir = os.path.dirname(os.path.abspath(manifest_path))
    checked = 0
    for idx, entry in enumerate(files):
        checked += 1
        if not isinstance(entry, dict):
            problems.append("entry %d must be an object" % idx)
            continue
        rel = entry.get("path")
        want_sha = entry.get("sha256")
        want_bytes = entry.get("bytes")
        if not isinstance(rel, str) or not rel:
            problems.append("entry %d missing valid 'path'" % idx)
            continue
        if os.path.isabs(rel):
            problems.append("entry %d path is absolute, not relative to the manifest folder: %s" % (idx, rel))
            continue
        full = os.path.join(base_dir, rel)
        base_real = os.path.realpath(base_dir)
        if os.path.commonpath([base_real, os.path.realpath(full)]) != base_real:
            problems.append("entry %d path leaves the manifest folder: %s" % (idx, rel))
            continue
        if not isinstance(want_bytes, int) or isinstance(want_bytes, bool):
            problems.append("entry %d 'bytes' must be an integer: %r" % (idx, want_bytes))
        if not os.path.isfile(full):
            problems.append("missing file: %s" % rel)
            continue
        got_bytes = os.path.getsize(full)
        if got_bytes != want_bytes:
            problems.append("byte count mismatch for %s: got %d, expected %r" % (rel, got_bytes, want_bytes))
        got_sha = sha256_file(full)
        if got_sha != want_sha:
            problems.append("sha256 mismatch for %s: got %s, expected %r" % (rel, got_sha, want_sha))

    return {"ok": not problems, "checked": checked, "problems": problems}


class FileTTS:
    """Wraps an inner TTS adapter and writes placeholder WAV + exact text files."""

    def __init__(self, out_dir, inner=None, fail_calls=None, fail_stop_calls=None):
        self.out_dir = out_dir
        self._inner = inner if inner is not None else FakeTTS(fail_calls, fail_stop_calls)
        self._counter = 0
        self.written = []

    @property
    def spoken(self):
        return self._inner.spoken

    @property
    def playing(self):
        return self._inner.playing

    def speak(self, text, lang="en"):
        """Write the local WAV and text files, then speak through the inner adapter.

        The files are written first, so a write failure leaves the inner adapter unchanged.
        A write failure raises AdapterError, so the loop records it as an observation.
        If the inner adapter raises, the new files are removed and the error propagates.
        The counter advances only after both steps succeed.
        """
        stem = "%03d" % (self._counter + 1)
        wav_name = stem + ".wav"
        wav_path = os.path.join(self.out_dir, wav_name)
        txt_path = os.path.join(self.out_dir, stem + ".txt")
        try:
            os.makedirs(self.out_dir, exist_ok=True)
            write_placeholder_wav(wav_path, text, lang)
            with open(txt_path, "w", encoding="utf-8") as fh:
                fh.write(text)
            entry = {
                "file": wav_name,
                "sha256": sha256_file(wav_path),
                "bytes": os.path.getsize(wav_path),
                "text": text,
                "lang": lang,
            }
        except OSError as exc:
            for partial in (wav_path, txt_path):
                try:
                    os.remove(partial)
                except OSError:
                    pass
            raise AdapterError("file_tts_write_failed: %s" % exc) from exc
        try:
            res = self._inner.speak(text, lang)
        except BaseException:
            for partial in (wav_path, txt_path):
                try:
                    os.remove(partial)
                except OSError:
                    pass
            raise
        self._counter += 1
        self.written.append(entry)
        return res

    def stop(self):
        return self._inner.stop()


TTSAdapter.register(FileTTS)
