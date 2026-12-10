"""Voice typing: the listener's event flow (with a stand-in for the Windows engine)
and the strict checks on saved voice settings."""

import tempfile
import unittest

from haven import voice


class _Args:
    def __init__(self, text=None, error=None):
        self.Result = type("R", (), {"Text": text})() if text is not None else None
        self.Error = error


class _Event:
    def __init__(self):
        self.handlers = []

    def __iadd__(self, h):
        self.handlers.append(h)
        return self

    def fire(self, args):
        for h in self.handlers:
            h(None, args)


class FakeEngine:
    def __init__(self):
        self.SpeechHypothesized = _Event()
        self.RecognizeCompleted = _Event()
        self.started = self.cancelled = self.disposed = False

    def RecognizeAsync(self, _mode):
        self.started = True

    def RecognizeAsyncCancel(self):
        self.cancelled = True
        self.RecognizeCompleted.fire(_Args())

    def Dispose(self):
        self.disposed = True


class TestListener(unittest.TestCase):
    def setUp(self):
        self.events, self.engine = [], FakeEngine()
        self.l = voice.Listener(self.events.append, engine_factory=lambda: self.engine)

    def test_words_arrive_then_final(self):
        self.l.start()
        self.assertTrue(self.engine.started)
        self.engine.SpeechHypothesized.fire(_Args("I feel"))
        self.engine.RecognizeCompleted.fire(_Args("I feel tired today"))
        self.assertEqual([e["state"] for e in self.events], ["listening", "partial", "final"])
        self.assertEqual(self.events[-1]["text"], "I feel tired today")
        self.assertTrue(self.engine.disposed)
        self.assertFalse(self.l.active)

    def test_cancel_and_silence_end_idle(self):
        self.l.start()
        self.l.stop()
        self.assertTrue(self.engine.cancelled)
        self.assertEqual(self.events[-1], {"state": "idle"})

    def test_only_one_session(self):
        self.l.start()
        self.l.start()
        self.assertEqual([e["state"] for e in self.events], ["listening"])

    def test_engine_problem_is_a_kind_error(self):
        def broken():
            raise voice.VoiceError("Haven can't use a microphone.")
        events = []
        voice.Listener(events.append, engine_factory=broken).start()
        self.assertEqual(events, [{"state": "error", "text": "Haven can't use a microphone."}])

    def test_long_text_is_capped(self):
        self.l.start()
        self.engine.RecognizeCompleted.fire(_Args("a" * 5000))
        self.assertEqual(len(self.events[-1]["text"]), voice.MAX_TEXT)

    def test_not_windows(self):
        import sys
        if sys.platform != "win32":
            with self.assertRaises(voice.VoiceError):
                voice._windows_engine()


class TestVoiceSettings(unittest.TestCase):
    def test_set_voice_validation(self):
        import os
        from haven import webapp

        class Client:
            model = "test"
            def health(self):
                return True, "ok"

        with tempfile.TemporaryDirectory() as d:
            os.environ["HAVEN_DATA_DIR"] = d
            try:
                api = webapp.Api(client=Client())
                self.assertIn("error", api.set_voice({"speak": True}))   # locked
                api.create("correct horse battery 9", "18+")
                self.assertFalse(api.state()["voice"]["speak"])
                ok = api.set_voice({"speak": True, "voice": "Microsoft Zira", "rate": 1.2})
                self.assertEqual(ok, {"speak": True, "voice": "Microsoft Zira", "rate": 1.2})
                for bad in [None, "x", {"speak": "yes"}, {"speak": True, "rate": 9},
                            {"speak": True, "rate": True}, {"speak": True, "voice": "v" * 500}]:
                    self.assertIn("error", api.set_voice(bad))
                self.assertEqual(api.state()["voice"]["rate"], 1.2)
                self.assertIn("error", api.listen("record-forever"))
                api._vault.close()
            finally:
                os.environ.pop("HAVEN_DATA_DIR", None)


if __name__ == "__main__":
    unittest.main()
