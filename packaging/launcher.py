"""Entry point for the installed Haven.exe (used by PyInstaller, not needed when running
from source). If Haven fails to start, it shows a plain message box instead of vanishing,
and saves the technical error (never chat text) to %LOCALAPPDATA%\\Haven\\logs\\crash.txt
so a tester can send it to you."""

import os
import sys
import traceback


def _report(exc: BaseException) -> None:
    detail = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    path = ""
    try:
        folder = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Haven", "logs")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "crash.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(detail)
    except OSError:
        pass
    message = ("Sorry, Haven couldn't start.\n\n"
               + (f"Technical details were saved to:\n{path}\n\n" if path else "")
               + "Please send that file to the person who gave you Haven. "
                 "It contains no chats or personal data.")
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, "Haven", 0x10)
            return
        except Exception:
            pass
    print(message, file=sys.stderr or sys.__stderr__)


def main() -> None:
    try:
        from haven.__main__ import main as haven_main
        haven_main()
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001 - last-resort handler
        _report(exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
