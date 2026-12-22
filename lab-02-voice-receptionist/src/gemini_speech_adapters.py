"""Speech STT/TTS adapters wrapping GeminiSpeechClient behind FakeSTT/FakeTTS interfaces."""

import hashlib
import os
from pathlib import Path

from adapter_interfaces import STTAdapter, TTSAdapter
from adapters import AdapterError
from gemini_speech_client import SpeechClientError, scrub


class GeminiSTT:
    """Replays pre-recorded caller WAV turns through Gemini STT.

    Never falls back to script text on error.
    """

    def __init__(self, turns, client, stt_models, case_id=""):
        self._turns = [dict(t) for t in turns]
        self._pos = 0
        self._client = client
        self._stt_models = tuple(stt_models)
        self._case_id = case_id
        self.transcripts: list[dict] = []
        self.fatal_error = None

    def listen(self):
        if self.fatal_error is not None:
            raise AdapterError(scrub(str(self.fatal_error))) from self.fatal_error
        if self._pos >= len(self._turns):
            return {"kind": "hangup"}
        item = self._turns[self._pos]
        self._pos += 1
        kind = item.get("kind") or item.get("speaker")
        if kind == "event":
            return {"kind": "event", "event": item["event"]}
        turn_num = int(item.get("turn", self._pos))
        wav_path = item.get("wav_path") or item.get("path")
        if not wav_path:
            raise AdapterError(scrub(f"missing wav_path for turn {turn_num}"))
        try:
            wav_bytes = Path(wav_path).read_bytes()
            res = self._client.transcribe_wav(
                wav_bytes,
                self._stt_models,
                case_id=self._case_id,
                turn=turn_num,
                direction="stt",
            )
        except SpeechClientError as exc:
            self.fatal_error = exc
            raise AdapterError(scrub(str(exc))) from exc
        except OSError as exc:
            raise AdapterError(scrub(f"stt_failed:{exc}")) from exc
        text = scrub(res["text"])
        self.transcripts.append({
            "case_id": self._case_id,
            "turn": turn_num,
            "wav_path": str(wav_path),
            "text": text,
            "model": res.get("model", ""),
            "response_model": scrub(res.get("response_model", "")),
            "response_shape": res.get("response_shape", ""),
        })
        return {"kind": "caller", "text": text}

    @property
    def remaining(self):
        return len(self._turns) - self._pos


class GeminiTTS:
    """Synthesizes receptionist speech to WAV files via Gemini TTS."""

    def __init__(
        self,
        out_dir,
        client,
        tts_models,
        voice="Puck",
        direction="receptionist_tts",
        case_id="",
        start_turn=1,
    ):
        self.out_dir = Path(out_dir)
        self._client = client
        self._tts_models = tuple(tts_models)
        self.voice = voice
        self.direction = direction
        self.case_id = case_id
        self._next_turn = int(start_turn)
        self.spoken: list[dict] = []
        self.playing = False
        self.written: list[dict] = []

    def speak(self, text, lang="en"):
        turn_num = self._next_turn
        self._next_turn += 1
        try:
            res = self._client.synthesize_wav(
                text,
                self._tts_models,
                voice=self.voice,
                case_id=self.case_id,
                turn=turn_num,
                direction=self.direction,
            )
            wav_bytes = res["wav_bytes"]
            self.out_dir.mkdir(parents=True, exist_ok=True)
            filename = f"turn_{turn_num:03d}.wav"
            out_path = self.out_dir / filename
            tmp_path = self.out_dir / f".{filename}.tmp"
            tmp_path.write_bytes(wav_bytes)
            os.replace(tmp_path, out_path)
        except (SpeechClientError, OSError, KeyError) as exc:
            raise AdapterError(scrub(f"tts_failed:{exc}")) from exc
        rec = {
            "path": str(out_path),
            "relpath": filename,
            "bytes": len(wav_bytes),
            "sha256": hashlib.sha256(wav_bytes).hexdigest(),
            "model": res.get("model", ""),
            "lang": lang,
            "text": text,
            "case_id": self.case_id,
            "turn": turn_num,
        }
        self.written.append(rec)
        self.spoken.append({"text": text, "lang": lang})
        self.playing = True
        return {"recorded": True, "chars": len(text), "path": str(out_path)}

    def stop(self):
        was = self.playing
        self.playing = False
        return {"was_playing": was}


STTAdapter.register(GeminiSTT)
TTSAdapter.register(GeminiTTS)
