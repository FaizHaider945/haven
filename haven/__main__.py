import sys


def classic():
    try:
        from .app import run
    except ModuleNotFoundError as e:
        if e.name in ("tkinter", "_tkinter"):
            sys.exit("Tkinter is missing. On Windows, reinstall Python from python.org with "
                     "'tcl/tk and IDLE' ticked.")
        raise
    run()


def main():
    if "--classic" in sys.argv[1:]:
        classic()
        return
    try:
        import webview  # noqa: F401
    except ImportError:
        print("The modern window needs pywebview:  pip install pywebview\n"
              "Opening the classic window for now.")
        classic()
        return
    from .webapp import run
    try:
        run()
    except Exception as e:  # e.g. WebView2 missing on very old Windows
        print(f"The modern window couldn't start ({e}). Opening the classic window.")
        classic()


if __name__ == "__main__":
    main()
