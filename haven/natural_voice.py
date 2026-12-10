"""Natural-sounding voices that run on this computer, using the Kokoro voice model
(Apache 2.0) through the kokoro-onnx library (MIT).

- The voice files are downloaded once (about 115 MB) when the user clicks a button,
  from two fixed GitHub addresses. After that, speaking needs no internet.
- Text is turned into speech on this PC. Nothing is sent anywhere and no audio is
  saved: each sentence becomes a short WAV in memory, is handed to the window to
  play, and is then forgotten.
"""

import io
import os
import re
import threading
import urllib.request
import wave
from pathlib import Path

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {   # file name -> (smallest believable size, largest believable size) in bytes
    "kokoro-v1.0.int8.onnx": (60_000_000, 200_000_000),
    "voices-v1.0.bin": (15_000_000, 60_000_000),
}

# Friendly names for a few of Kokoro's best English voices.
VOICES = [
    {"id": "af_heart", "name": "Heart", "gender": "female", "accent": "US"},
    {"id": "af_bella", "name": "Bella", "gender": "female", "accent": "US"},
    {"id": "bf_emma", "name": "Emma", "gender": "female", "accent": "UK"},
    {"id": "am_michael", "name": "Michael", "gender": "male", "accent": "US"},
    {"id": "am_puck", "name": "Puck", "gender": "male", "accent": "US"},
    {"id": "am_fenrir", "name": "Fenrir", "gender": "male", "accent": "US"},
    {"id": "bm_george", "name": "George", "gender": "male", "accent": "UK"},
]
VOICE_IDS = {v["id"] for v in VOICES}
# Each character's own voice, used when the user leaves the choice on "Automatic".
CHARACTER_VOICES = {"haven": "af_heart", "hero": "am_puck", "sensei": "af_bella",
                    "sam": "am_michael", "nana": "bf_emma", "coach": "am_fenrir"}
MAX_TEXT = 3000


def voice_for(character_id: str, chosen: str) -> str:
    if chosen in VOICE_IDS:
        return chosen
    return CHARACTER_VOICES.get(character_id, "af_heart")


def sentences(text: str) -> list[str]:
    """Split into sentence-sized pieces so speech can start after the first one."""
    text = re.sub(r"\*\*", "", str(text))[:MAX_TEXT]
    text = re.sub(r"https?://\S+", "", text)
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    out = []
    for p in parts:
        p = re.sub(r"[^\w\s.,!?;:'\"()\-–—%&/]", "", p).strip()
        if p and any(ch.isalnum() for ch in p):
            out.append(p)
    return out


def to_wav(samples, rate: int) -> bytes:
    """Float samples (-1..1) -> 16-bit mono WAV bytes, in memory only."""
    if hasattr(samples, "astype"):       # numpy array from the voice model: fast path
        import numpy as np
        data = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    else:
        import array
        data = array.array("h", (int(max(-1.0, min(1.0, float(s))) * 32767) for s in samples)).tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(rate))
        w.writeframes(data)
    return buf.getvalue()


def _kokoro_factory(folder: Path):
    from kokoro_onnx import Kokoro   # loaded only when first needed
    return Kokoro(str(folder / "kokoro-v1.0.int8.onnx"), str(folder / "voices-v1.0.bin"))


def library_available() -> bool:
    try:
        import importlib.util
        return importlib.util.find_spec("kokoro_onnx") is not None
    except Exception:
        return False


class NaturalVoice:
    """Downloads the voice files once, then turns text into speech on this PC.
    Reports through emit(dict)."""

    def __init__(self, folder: Path, emit, engine_factory=_kokoro_factory, base_url=RELEASE,
                 available=library_available, files=None):
        self.folder = Path(folder)
        self.files = dict(files or FILES)
        self._emit = emit
        self._factory = engine_factory
        self._base = base_url
        self._available = available
        self._engine = None
        self._lock = threading.Lock()
        self._gen = 0
        self.downloading = False

    # -------------------------------------------------------------- status

    def installed(self) -> bool:
        for name, (lo, hi) in self.files.items():
            p = self.folder / name
            if not p.is_file() or not lo <= p.stat().st_size <= hi:
                return False
        return True

    def status(self) -> dict:
        return {"library": bool(self._available()), "installed": self.installed(),
                "downloading": self.downloading, "voices": VOICES}

    # ------------------------------------------------------------ download

    def download(self) -> None:
        with self._lock:
            if self.downloading:
                return
            self.downloading = True
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            total = sum(lo for lo, _hi in self.files.values())
            done_before = 0
            for name, (lo, hi) in self.files.items():
                target = self.folder / name
                if target.is_file() and lo <= target.stat().st_size <= hi:
                    done_before += target.stat().st_size
                    continue
                part = target.with_suffix(target.suffix + ".part")
                got = 0
                with urllib.request.urlopen(self._base + name, timeout=60) as r, open(part, "wb") as f:
                    size = int(r.headers.get("Content-Length") or 0)
                    if size and not lo <= size <= hi:
                        raise ValueError("unexpected size")
                    while True:
                        chunk = r.read(256 * 1024)
                        if not chunk:
                            break
                        got += len(chunk)
                        if got > hi:
                            raise ValueError("file too large")
                        f.write(chunk)
                        if size:
                            pct = int((done_before + got) * 100 / max(total, done_before + size))
                            self._emit({"type": "voicedl", "percent": min(pct, 99),
                                        "text": f"Downloading natural voices… {(done_before + got) / 1e6:.0f} MB"})
                if not lo <= got <= hi:
                    raise ValueError("incomplete download")
                os.replace(part, target)
                done_before += got
            self._emit({"type": "voicedl", "percent": 100, "done": True})
        except Exception:
            for name in self.files:
                p = self.folder / (name + ".part")
                try:
                    p.unlink()
                except OSError:
                    pass
            self._emit({"type": "voicedl", "error": "The voice download stopped. Check your internet and try again."})
        finally:
            self.downloading = False

    # --------------------------------------------------------------- speak

    def stop(self) -> None:
        with self._lock:
            self._gen += 1

    def speak(self, text: str, voice: str, speed: float = 1.0) -> None:
        """Turn text into speech sentence by sentence; each piece goes to the window as
        {"type": "audio", "seq", "wav" (base64), "last"}. A newer call or stop() cancels."""
        import base64
        if voice not in VOICE_IDS:
            voice = "af_heart"
        speed = max(0.6, min(1.6, float(speed)))
        with self._lock:
            self._gen += 1
            gen = self._gen
        parts = sentences(text)
        try:
            if self._engine is None:
                self._engine = self._factory(self.folder)
            for i, part in enumerate(parts):
                if gen != self._gen:
                    return
                samples, rate = self._engine.create(part, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us")
                if gen != self._gen:
                    return
                self._emit({"type": "audio", "gen": gen, "seq": i, "last": i == len(parts) - 1,
                            "wav": base64.b64encode(to_wav(samples, rate)).decode("ascii")})
        except Exception:
            self._emit({"type": "audio", "gen": gen, "error": "The natural voice couldn't speak. Haven will use the Windows voice."})
