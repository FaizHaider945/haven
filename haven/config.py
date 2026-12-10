"""Settings. Override any of them with environment variables."""

import os
import sys
from pathlib import Path

APP_NAME = "Haven"

# The local model server. Haven refuses to talk to anything that isn't on this
# computer unless HAVEN_ALLOW_REMOTE=1 is set (see llm.py).
OLLAMA_URL = os.environ.get("HAVEN_OLLAMA_URL", "http://127.0.0.1:11434")

# A 3B model fits comfortably in 8 GB of RAM. Try "qwen2.5:3b" or "gemma3:4b" too.
MODEL = os.environ.get("HAVEN_MODEL", "llama3.2:3b")

ALLOW_REMOTE = os.environ.get("HAVEN_ALLOW_REMOTE") == "1"

# The optional "Search online" button for characters (sends only a character name to
# Wikipedia, after asking). Set HAVEN_NO_ONLINE=1 to switch it off completely.
ALLOW_ONLINE_LOOKUP = os.environ.get("HAVEN_NO_ONLINE") != "1"

CONTEXT_TOKENS = 4096
TEMPERATURE = 0.6
MAX_HISTORY_MESSAGES = 12      # earlier turns sent to the model each time
CRISIS_STICKY_TURNS = 3        # replies that stay in crisis mode after a flag

PACKAGE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = PACKAGE_DIR / "knowledge_base"
HELPLINES_FILE = PACKAGE_DIR / "helplines.json"


def data_dir() -> Path:
    """Where the encrypted database lives (%APPDATA%\\Haven on Windows)."""
    override = os.environ.get("HAVEN_DATA_DIR")
    if override:
        base = Path(override)
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            base.chmod(0o700)   # only this user can open the folder
        except OSError:
            pass
    return base
