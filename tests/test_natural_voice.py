"""Natural voices: sentence splitting, WAV building, the one-time download (from a local
stand-in server) with size checks, and speaking with a stand-in voice engine."""

import base64
import io
import tempfile
import threading
import unittest
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from haven import natural_voice as nv

SMALL = {"kokoro-v1.0.int8.onnx": (1000, 5000), "voices-v1.0.bin": (500, 3000)}


class Engine:
    def __init__(self):
        self.calls = []

    def create(self, text, voice, speed, lang):
        self.calls.append((text, voice, speed, lang))
        return [0.0, 0.5, -0.5, 1.5], 24000


def serve(sizes):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            name = self.path.rsplit("/", 1)[-1]
            body = b"x" * sizes.get(name, 0)
            self.send_response(200 if name in sizes else 404)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


class TestText(unittest.TestCase):
    def test_sentences(self):
        self.assertEqual(nv.sentences("Hi there! **How** are you?\n\nI'm here. \U0001F319"),
                         ["Hi there!", "How are you?", "I'm here."])
        self.assertEqual(nv.sentences("see https://example.com now"), ["see  now"])
        self.assertEqual(nv.sentences("..."), [])

    def test_wav(self):
        data = nv.to_wav([0.0, 1.0, -2.0], 24000)
        with wave.open(io.BytesIO(data)) as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()), (1, 2, 24000, 3))

    def test_character_voices(self):
        self.assertEqual(nv.voice_for("nana", "auto"), "bf_emma")
        self.assertEqual(nv.voice_for("nana", "am_michael"), "am_michael")
        self.assertEqual(nv.voice_for("custom", "../../evil"), "af_heart")
        genders = {v["gender"] for v in nv.VOICES}
        self.assertEqual(genders, {"male", "female"})


class TestDownloadAndSpeak(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.events = []

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, base, engine=None):
        return nv.NaturalVoice(Path(self.tmp.name) / "voices", self.events.append,
                               engine_factory=lambda folder: engine or Engine(), base_url=base,
                               available=lambda: True, files=SMALL)

    def test_download_then_installed(self):
        srv, base = serve({"kokoro-v1.0.int8.onnx": 2000, "voices-v1.0.bin": 800})
        try:
            v = self.make(base)
            self.assertFalse(v.installed())
            v.download()
            self.assertTrue(v.installed())
            self.assertTrue(self.events[-1].get("done"))
            self.assertFalse(any(p.suffix == ".part" for p in (Path(self.tmp.name) / "voices").iterdir()))
        finally:
            srv.shutdown()

    def test_wrong_size_rejected(self):
        srv, base = serve({"kokoro-v1.0.int8.onnx": 99999, "voices-v1.0.bin": 800})
        try:
            v = self.make(base)
            v.download()
            self.assertFalse(v.installed())
            self.assertIn("error", self.events[-1])
            self.assertFalse(any(p.suffix == ".part" for p in (Path(self.tmp.name) / "voices").iterdir()))
        finally:
            srv.shutdown()

    def test_speak_sends_wav_per_sentence(self):
        eng = Engine()
        v = self.make("http://unused/", eng)
        v.speak("Hello there. How are you?", "bm_george", 1.2)
        audio = [e for e in self.events if e["type"] == "audio"]
        self.assertEqual([a["seq"] for a in audio], [0, 1])
        self.assertTrue(audio[-1]["last"])
        self.assertEqual(base64.b64decode(audio[0]["wav"])[:4], b"RIFF")
        self.assertEqual(eng.calls[0][1:], ("bm_george", 1.2, "en-gb"))

    def test_unknown_voice_and_cancel(self):
        eng = Engine()
        v = self.make("http://unused/", eng)

        def create(text, voice, speed, lang):
            v.stop()   # the user pressed stop while the first sentence was being made
            return [0.0], 24000
        eng.create = create
        v.speak("One. Two. Three.", "not-a-voice")
        self.assertEqual([e for e in self.events if e["type"] == "audio"], [])

    def test_engine_failure_is_reported(self):
        def broken(folder):
            raise RuntimeError("no model")
        v = nv.NaturalVoice(Path(self.tmp.name), self.events.append, engine_factory=broken,
                            available=lambda: True, files=SMALL)
        v.speak("Hello.", "af_heart")
        self.assertIn("error", self.events[-1])


if __name__ == "__main__":
    unittest.main()
