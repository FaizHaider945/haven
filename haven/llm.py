"""Minimal Ollama client using only the standard library.

Privacy guard: refuses any server that isn't on this computer (loopback), and
ignores system proxy settings so conversation text can't be routed elsewhere.
"""

import ipaddress
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Iterator
from urllib.parse import urlparse

from . import config

# The only page Haven ever opens for setup (in the user's normal browser, never inside Haven).
OLLAMA_DOWNLOAD_URL = "https://ollama.com/download/windows"


class OllamaError(Exception):
    pass


def find_ollama() -> str | None:
    """Where Ollama is installed, or None. Only well-known places are checked."""
    candidates = []
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            folder = os.path.join(local, "Programs", "Ollama")
            candidates += [os.path.join(folder, "ollama app.exe"), os.path.join(folder, "ollama.exe")]
    found = shutil.which("ollama")
    if found:
        candidates.append(found)
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def start_ollama() -> bool:
    """Start the installed Ollama engine in the background. Returns False if not installed."""
    path = find_ollama()
    if not path:
        return False
    args = [path] if path.lower().endswith("ollama app.exe") else [path, "serve"]
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW
    try:
        subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
    except OSError:
        return False
    return True


def is_loopback(host: str | None) -> bool:
    if not host:
        return False
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class OllamaClient:
    def __init__(self, base_url: str = config.OLLAMA_URL, model: str = config.MODEL,
                 allow_remote: bool = config.ALLOW_REMOTE, timeout: float = 300):
        host = urlparse(base_url).hostname
        if not allow_remote and not is_loopback(host):
            raise ValueError(
                f"Refusing to send conversations to '{host}'. Haven only talks to a model "
                "running on this computer. Set HAVEN_ALLOW_REMOTE=1 to override."
            )
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def check(self) -> dict:
        """What the first-run setup needs to know: stage is one of
        'no_engine' (Ollama not installed), 'not_running', 'no_model' or 'ready'."""
        try:
            with self._opener.open(f"{self.base_url}/api/tags", timeout=5) as r:
                tags = json.load(r)
        except (urllib.error.URLError, OSError, ValueError):
            if find_ollama():
                return {"stage": "not_running", "ok": False,
                        "text": "The local AI engine (Ollama) is installed but not running."}
            return {"stage": "no_engine", "ok": False,
                    "text": "Haven needs a free AI engine called Ollama to think. It runs only on this computer."}
        names = {m.get("name", "") for m in tags.get("models", []) if isinstance(m, dict)}
        wanted = self.model if ":" in self.model else f"{self.model}:latest"
        if wanted not in names:
            return {"stage": "no_model", "ok": False,
                    "text": f"One last step: download Haven's AI model ({self.model}, about 2 GB, only once)."}
        return {"stage": "ready", "ok": True, "text": f"Ready · {self.model} · running only on this computer"}

    def health(self) -> tuple[bool, str]:
        c = self.check()
        return c["ok"], c["text"]

    def pull(self, on_progress) -> None:
        """Download the model through the local Ollama engine, reporting 0-100 percent.
        Only the model name is sent, and only to the local engine."""
        req = urllib.request.Request(
            f"{self.base_url}/api/pull",
            data=json.dumps({"model": self.model, "stream": True}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        sizes: dict[str, list[int]] = {}
        try:
            with self._opener.open(req, timeout=self.timeout) as r:
                for raw in r:
                    line = raw.strip()
                    if not line:
                        continue
                    chunk = json.loads(line)
                    if "error" in chunk:
                        raise OllamaError(str(chunk["error"])[:200])
                    digest, total = chunk.get("digest"), chunk.get("total")
                    if digest and isinstance(total, int) and total > 0:
                        done = chunk.get("completed")
                        sizes[digest] = [total, done if isinstance(done, int) else 0]
                    all_total = sum(t for t, _ in sizes.values())
                    all_done = sum(min(d, t) for t, d in sizes.values())
                    pct = int(all_done * 100 / all_total) if all_total else 0
                    on_progress(min(pct, 99), str(chunk.get("status", ""))[:80], all_done, all_total)
                    if chunk.get("status") == "success":
                        on_progress(100, "success", all_total, all_total)
                        return
        except urllib.error.HTTPError as e:
            raise OllamaError(f"The download failed ({e.code}). Check your internet and try again.") from e
        except (urllib.error.URLError, OSError) as e:
            raise OllamaError("The download stopped. Check your internet and try again; "
                              "it continues where it left off.") from e
        raise OllamaError("The download didn't finish. Please try again.")

    def chat_stream(self, messages: list[dict]) -> Iterator[str]:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "keep_alive": "10m",
            "options": {"temperature": config.TEMPERATURE, "num_ctx": config.CONTEXT_TOKENS,
                        "num_predict": 400},
        }
        req = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with self._opener.open(req, timeout=self.timeout) as r:
                for raw in r:
                    line = raw.strip()
                    if not line:
                        continue
                    chunk = json.loads(line)
                    if "error" in chunk:
                        raise OllamaError(chunk["error"])
                    text = chunk.get("message", {}).get("content", "")
                    if text:
                        yield text
                    if chunk.get("done"):
                        return
        except urllib.error.HTTPError as e:
            raise OllamaError(f"The local model returned an error ({e.code}).") from e
        except (urllib.error.URLError, OSError) as e:
            raise OllamaError(
                "Couldn't reach the local AI engine. Is Ollama running?"
            ) from e
