"""Offline voice typing for Haven, using Windows' built-in speech recognizer
(System.Speech, the classic desktop engine). It runs entirely on this computer:
no audio or text is sent anywhere, and nothing is recorded to disk.

How it works: the user taps the mic, speaks one message, and stops talking. The
words appear in the message box (never sent automatically), so the user can fix
any mistakes first. Tapping the mic again cancels.

Reading replies aloud is done in the window itself (app.js), with local voices only.
"""

import sys
import threading

INITIAL_SILENCE_S = 7     # give up if nothing is said for this long
END_SILENCE_S = 1.3       # a pause this long ends the message
MAX_TEXT = 2000


class VoiceError(Exception):
    pass


def _windows_engine():
    """Create a System.Speech recognizer for an installed English (or any) language."""
    if sys.platform != "win32":
        raise VoiceError("Voice typing works on Windows only.")
    try:
        import clr  # pythonnet, already used by the app window
        clr.AddReference("System.Speech")
        from System import TimeSpan
        from System.Speech.Recognition import DictationGrammar, SpeechRecognitionEngine
    except Exception as e:  # pragma: no cover - depends on the PC
        raise VoiceError("Windows speech recognition isn't available on this PC.") from e
    installed = list(SpeechRecognitionEngine.InstalledRecognizers())
    if not installed:
        raise VoiceError("No speech recognizer is installed. In Windows Settings > Time & Language > "
                         "Speech, add an English speech pack, then try again.")
    info = next((r for r in installed if str(r.Culture.Name).lower().startswith("en")), installed[0])
    engine = SpeechRecognitionEngine(info)
    engine.LoadGrammar(DictationGrammar())
    try:
        engine.SetInputToDefaultAudioDevice()
    except Exception as e:
        engine.Dispose()
        raise VoiceError("Haven can't use a microphone. Check one is plugged in, and in Windows "
                         "Settings > Privacy > Microphone turn on 'Allow desktop apps to access "
                         "your microphone'.") from e
    engine.InitialSilenceTimeout = TimeSpan.FromSeconds(INITIAL_SILENCE_S)
    engine.EndSilenceTimeout = TimeSpan.FromSeconds(END_SILENCE_S)
    return engine


class Listener:
    """One voice-typing session at a time. Reports progress through `emit(dict)`:
    {"state": "listening"} -> {"state": "partial", "text"} ... -> {"state": "final", "text"}
    or {"state": "idle"} (nothing heard / cancelled) or {"state": "error", "text"}."""

    def __init__(self, emit, engine_factory=_windows_engine):
        self._emit = emit
        self._factory = engine_factory
        self._engine = None
        self._lock = threading.Lock()

    @property
    def active(self) -> bool:
        return self._engine is not None

    def start(self) -> None:
        with self._lock:
            if self._engine is not None:
                return
            try:
                engine = self._factory()
            except VoiceError as e:
                self._emit({"state": "error", "text": str(e)})
                return
            except Exception:
                self._emit({"state": "error", "text": "Voice typing couldn't start on this PC."})
                return
            self._engine = engine
        engine.SpeechHypothesized += self._on_partial
        engine.RecognizeCompleted += self._on_done
        self._emit({"state": "listening"})
        try:
            from System.Speech.Recognition import RecognizeMode
            mode = RecognizeMode.Single
        except Exception:
            mode = 0   # RecognizeMode.Single, for test engines
        try:
            engine.RecognizeAsync(mode)
        except Exception:
            self._finish({"state": "error", "text": "Voice typing couldn't start on this PC."})

    def stop(self) -> None:
        """Cancel the current session (the user tapped the mic again, or Haven locked)."""
        engine = self._engine
        if engine is not None:
            try:
                engine.RecognizeAsyncCancel()
            except Exception:
                self._finish({"state": "idle"})

    # --------------------------------------------------------------- events

    def _on_partial(self, _sender, args):
        try:
            text = str(args.Result.Text)[:MAX_TEXT]
        except Exception:
            return
        if text:
            self._emit({"state": "partial", "text": text})

    def _on_done(self, _sender, args):
        if getattr(args, "Error", None) is not None:
            self._finish({"state": "error", "text": "Voice typing stopped because of a microphone problem."})
            return
        result = getattr(args, "Result", None)
        text = str(result.Text).strip()[:MAX_TEXT] if result is not None else ""
        self._finish({"state": "final", "text": text} if text else {"state": "idle"})

    def _finish(self, event):
        with self._lock:
            engine, self._engine = self._engine, None
        if engine is not None:
            try:
                engine.Dispose()
            except Exception:
                pass
        self._emit(event)
