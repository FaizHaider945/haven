"""Modern window: the HTML/CSS/JS interface in haven/web, shown with pywebview.

Security design:
- The page is passed as an HTML string, so there is no local web server that other
  programs or websites could talk to.
- Its Content-Security-Policy blocks all network access from the page.
- Only the public methods of `Api` are callable from the page. Every input is checked here,
  because the page is treated as untrusted.
"""

import base64
import io
import queue
import re
import threading
import time
from pathlib import Path

from . import (__version__, brain, characters, checkins, config, exercises, images,
               insights, lookup, prompts, safetyplan, themes)
from .engine import Companion
from .knowledge import KnowledgeBase
from . import llm, natural_voice, voice
from .llm import OllamaClient, OllamaError
from .safety import Level, assess, crisis_message, helplines_text, load_helplines, youth_text
from .storage import Vault

WEB_DIR = Path(__file__).resolve().parent / "web"
MAX_MESSAGE = 4000
MAX_NOTE = 2000
MAX_PASSPHRASE = 256
WALLPAPERS = {"sage": "Calm sage", "ocean": "Ocean", "sunset": "Sunset", "night": "Night sky",
              "sakura": "Sakura", "comic": "Comic dots", "plain": "Plain"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
AGES = {"13-17": "teen", "18+": "adult"}
FOLLOWUP_SECONDS = 72 * 3600     # remember a crisis for 3 days
UNDER_13 = {
    "ok": False, "under13": True,
    "message": "Haven is made for teenagers and adults, so it isn't the right app for you yet. "
               "If something is bothering you, please talk to a parent, carer, teacher or school "
               "counselor. They want to help.",
}
TEEN_ONLY_ERROR = "Custom characters and online search are for adults (18+)."

# First word of a note's evidence line -> short badge label and color.
EVIDENCE_LEVELS = {
    "strong": ("Strong", "#2E8B57"), "well-established": ("Established", "#2E8B57"),
    "moderate": ("Moderate", "#3A7BD5"), "promising": ("Promising", "#3A7BD5"),
    "association": ("Link only", "#C77C02"), "early": ("Early", "#C77C02"),
    "small": ("Small effect", "#C77C02"), "limited": ("Limited", "#C77C02"),
    "common": ("Clinical skill", "#3A7BD5"), "experimental": ("Experimental", "#B3412F"),
}


def build_html() -> str:
    """Inline the CSS and JS into one page (no files are loaded at run time)."""
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    css = (WEB_DIR / "style.css").read_text(encoding="utf-8")
    js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    if "</script" in js.lower() or "</style" in css.lower():
        raise ValueError("asset would break out of its tag")
    return html.replace("/*STYLE*/", css, 1).replace("/*SCRIPT*/", js, 1)


def evidence_level(evidence: str):
    words = re.findall(r"[a-z-]+", (evidence or "").lower())
    return EVIDENCE_LEVELS.get(words[0] if words else "", ("General", "#6B7280"))


def image_data_url(path) -> str | None:
    """A safe, size-limited data: URL for a wallpaper picture, or None."""
    kind = images.check(path)
    if not kind:
        return None
    try:
        try:
            from PIL import ImageOps
        except ImportError:
            size = Path(path).stat().st_size
            if kind == "bmp" or size > 6 * 1024 * 1024:
                return None
            return f"data:image/{kind};base64," + base64.b64encode(Path(path).read_bytes()).decode()
        with images.open_pillow(path) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")
            img.thumbnail((1920, 1920))
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


class Api:
    """Everything the page can ask for. Public methods only; state lives in _attributes."""

    def __init__(self, client=None, vault_path=None):
        self._vault = Vault(vault_path or (config.data_dir() / "haven.db"))
        self._client_override = client
        self._client = None
        self._helplines = load_helplines()
        self._events: queue.Queue = queue.Queue()
        self._busy = False
        self._lock = threading.Lock()
        self._companion: Companion | None = None
        self._kb: KnowledgeBase | None = None
        self._settings: dict = {}
        self._window = None
        self._pulling = False
        self._listener = voice.Listener(lambda ev: self._events.put(dict(ev, type="voice")))
        self._natural = natural_voice.NaturalVoice(config.data_dir() / "voices", self._events.put)

    # ------------------------------------------------------------ helpers

    def _ready(self) -> bool:
        return self._companion is not None and self._vault.unlocked

    def _save(self):
        self._vault.save_settings(self._settings)

    def _start(self):
        self._client = self._client_override or OllamaClient()
        self._kb = KnowledgeBase(config.KNOWLEDGE_DIR)
        self._settings = self._vault.get_settings()
        teen = self._teen()
        character = characters.from_dict(self._settings.get("character"))
        if teen and character.id == "custom":
            character = characters.DEFAULT
        themes.apply(self._settings.get("theme", "light"), self._settings.get("theme_color"))
        self._companion = Companion(self._client, self._vault, self._kb, self._helplines,
                                    character=character, teen=teen,
                                    safety_plan=self._settings.get("safety_plan"),
                                    on_crisis=self._record_crisis)
        if self._recent_crisis():
            self._companion.followup_turns = 3
        threading.Thread(target=self._health, daemon=True).start()

    def _teen(self) -> bool:
        return self._settings.get("age") == "teen"

    def _record_crisis(self):
        """Remember (encrypted) that a crisis happened, so the next sessions check in."""
        try:
            self._settings["last_crisis"] = time.time()
            self._save()
        except Exception:
            pass   # never let bookkeeping break the crisis response

    def _recent_crisis(self) -> bool:
        last = self._settings.get("last_crisis")
        return isinstance(last, (int, float)) and time.time() - last < FOLLOWUP_SECONDS

    def _check(self) -> dict:
        try:
            if hasattr(self._client, "check"):
                c = self._client.check()
                return {"ok": bool(c.get("ok")), "stage": c.get("stage", ""), "text": str(c.get("text", ""))}
            ok, msg = self._client.health()
            return {"ok": ok, "stage": "ready" if ok else "", "text": msg}
        except Exception as e:   # a broken client must never crash the app
            return {"ok": False, "stage": "", "text": f"Couldn't check the local AI: {e}"}

    def _health(self, auto_start=True):
        c = self._check()
        if c["stage"] == "not_running" and auto_start and not self._client_override:
            # First try: quietly start the installed engine, then look again.
            self._events.put(dict(c, type="status", text="Starting the local AI engine…", working=True))
            if llm.start_ollama():
                for _ in range(20):
                    time.sleep(1)
                    c = self._check()
                    if c["stage"] != "not_running":
                        break
        self._events.put(dict(c, type="status"))

    def _pull(self):
        def progress(pct, status, done, total):
            mb = f"{done / 1e9:.2f} of {total / 1e9:.2f} GB" if total else status
            self._events.put({"type": "setup", "percent": pct, "text": f"Downloading the AI model… {mb}"})
        try:
            self._client.pull(progress)
        except (OllamaError, ValueError) as e:
            self._events.put({"type": "setup", "error": str(e)})
        except Exception:
            self._events.put({"type": "setup", "error": "The download stopped. Please try again."})
        finally:
            self._pulling = False
        self._health(auto_start=False)

    def _wallpaper(self) -> dict:
        wid = self._settings.get("wallpaper", "sage")
        if wid == "custom":
            url = image_data_url(self._settings.get("wallpaper_path", ""))
            if url:
                return {"id": "custom", "image": url}
            wid = "sage"
        return {"id": wid if wid in WALLPAPERS else "sage"}

    def _theme(self) -> dict:
        tid = self._settings.get("theme", "light")
        return {"id": tid, "color": self._settings.get("theme_color"),
                "colors": themes.build(tid, self._settings.get("theme_color"))}

    # -------------------------------------------------------------- unlock

    def boot(self):
        return {"exists": self._vault.exists()}

    def create(self, passphrase, age=None):
        if age == "under13":
            return dict(UNDER_13, youth=youth_text(self._helplines))
        if age not in AGES:
            return {"ok": False, "error": "Please choose your age group."}
        if not isinstance(passphrase, str) or not 8 <= len(passphrase) <= MAX_PASSPHRASE:
            return {"ok": False, "error": "Please use 8 to 256 characters."}
        if self._vault.exists():
            return {"ok": False, "error": "A private space already exists on this computer."}
        self._vault.create(passphrase)
        self._vault.save_settings({"age": AGES[age]})
        self._start()
        return {"ok": True}

    def set_age(self, age):
        """Only for vaults made before the age question existed. Can be set once."""
        if not self._ready():
            return {"ok": False, "error": "Haven is locked."}
        if self._settings.get("age"):
            return {"ok": False, "error": "Your age group is already set."}
        if age == "under13":
            self.lock()
            return dict(UNDER_13, youth=youth_text(self._helplines))
        if age not in AGES:
            return {"ok": False, "error": "Please choose your age group."}
        self._settings["age"] = AGES[age]
        self._save()
        self._start()
        return {"ok": True}

    def lock(self):
        """Close the vault: the key is dropped and nothing can be read until the passphrase
        is entered again. Called by the Lock button and after inactivity."""
        with self._lock:
            if self._busy:
                return {"ok": False, "error": "busy"}
        self._listener.stop()
        self._natural.stop()
        self._companion = None
        self._settings = {}
        self._vault.close()
        while not self._events.empty():
            try:
                self._events.get_nowait()
            except queue.Empty:
                break
        return {"ok": True}

    def unlock(self, passphrase):
        if not isinstance(passphrase, str) or not passphrase or len(passphrase) > MAX_PASSPHRASE:
            return {"ok": False, "error": "That passphrase didn't work."}
        if not self._vault.unlock(passphrase):   # the vault slows down repeated guesses
            return {"ok": False, "error": "That passphrase didn't work."}
        self._start()
        return {"ok": True}

    # --------------------------------------------------------------- setup

    def setup(self, action):
        """First-run setup of the local AI engine. Only these fixed actions exist."""
        if not self._ready():
            return {"ok": False, "error": "Haven is locked."}
        if action == "check":
            threading.Thread(target=self._health, daemon=True).start()
        elif action == "download_page":
            import webbrowser
            webbrowser.open(llm.OLLAMA_DOWNLOAD_URL)   # a fixed address, in the normal browser
        elif action == "start":
            if not llm.start_ollama():
                return {"ok": False, "error": "Ollama isn't installed yet."}
            threading.Thread(target=self._health, kwargs={"auto_start": False}, daemon=True).start()
        elif action == "pull":
            if not hasattr(self._client, "pull"):
                return {"ok": False, "error": "Not available."}
            with self._lock:
                if self._pulling:
                    return {"ok": True, "already": True}
                self._pulling = True
            threading.Thread(target=self._pull, daemon=True).start()
        else:
            return {"ok": False, "error": "Unknown action."}
        return {"ok": True}

    # --------------------------------------------------------------- state

    def state(self):
        if not self._ready():
            return {"error": "locked"}
        return {
            "version": __version__,
            "model": self._client.model if hasattr(self._client, "model") else config.MODEL,
            "character": characters.to_dict(self._companion.character),
            "presets": [characters.to_dict(c) for c in characters.PRESETS],
            "colors": characters.COLORS,
            "symbols": characters.SYMBOLS,
            "wallpaper": self._wallpaper(),
            "wallpapers": [{"id": k, "label": v} for k, v in WALLPAPERS.items()],
            "theme": self._theme(),
            "themes": [{"id": k, "label": label, "colors": themes.build(k)}
                       for k, (label, _c) in themes.THEMES.items()],
            "helplines": helplines_text(self._helplines),
            "privacy_note": prompts.PRIVACY_NOTE,
            "online_allowed": config.ALLOW_ONLINE_LOOKUP and not self._teen(),
            "age": self._settings.get("age"),
            "teen": self._teen(),
            "followup": self._recent_crisis(),
            "youth_helplines": youth_text(self._helplines),
            "safety_plan_steps": [{"key": k, "title": t, "hint": h} for k, t, h in safetyplan.STEPS],
            "has_safety_plan": not safetyplan.is_empty(self._settings.get("safety_plan")),
            "voice": self._voice_prefs(),
        }

    # --------------------------------------------------------------- voice

    def _voice_prefs(self) -> dict:
        v = self._settings.get("voice")
        v = v if isinstance(v, dict) else {}
        rate = v.get("rate", 1.0)
        return {
            "speak": v.get("speak") is True,
            "voice": v.get("voice") if isinstance(v.get("voice"), str) else "",
            "rate": rate if isinstance(rate, (int, float)) and 0.6 <= rate <= 1.6 else 1.0,
        }

    def set_voice(self, prefs):
        """Save the read-aloud settings. Only these three fixed fields are kept."""
        if not self._ready():
            return {"error": "Haven is locked."}
        if not isinstance(prefs, dict):
            return {"error": "Invalid settings."}
        speak, name, rate = prefs.get("speak"), prefs.get("voice", ""), prefs.get("rate", 1.0)
        if not isinstance(speak, bool) or not isinstance(name, str) or len(name) > 120:
            return {"error": "Invalid settings."}
        if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0.6 <= rate <= 1.6:
            return {"error": "Invalid settings."}
        self._settings["voice"] = {"speak": speak, "voice": name, "rate": round(float(rate), 2)}
        self._save()
        return self._voice_prefs()

    def natural_voice(self, action):
        """Natural voices on this PC: 'status', or 'download' (one time, about 115 MB)."""
        if not self._ready():
            return {"error": "Haven is locked."}
        if action == "status":
            return self._natural.status()
        if action == "download":
            if not self._natural.status()["library"]:
                return {"error": "Natural voices aren't included in this version of Haven."}
            threading.Thread(target=self._natural.download, daemon=True).start()
            return {"ok": True}
        return {"error": "Unknown action."}

    def say(self, text, voice_id):
        """Read text aloud with a natural voice. The audio is made on this PC and kept in memory only."""
        if not self._ready():
            return {"error": "Haven is locked."}
        if not isinstance(text, str) or not text.strip() or not isinstance(voice_id, str):
            return {"error": "Nothing to say."}
        if not self._natural.installed():
            return {"error": "Natural voices aren't downloaded yet."}
        chosen = natural_voice.voice_for(self._companion.character.id, voice_id)
        rate = self._voice_prefs()["rate"]
        threading.Thread(target=self._natural.speak, args=(text[:natural_voice.MAX_TEXT], chosen, rate),
                         daemon=True).start()
        return {"ok": True, "voice": chosen}

    def hush(self):
        self._natural.stop()
        return {"ok": True}

    def listen(self, action):
        """Voice typing on this PC: 'start' or 'stop'. Words come back as events."""
        if not self._ready():
            return {"error": "Haven is locked."}
        if action == "start":
            threading.Thread(target=self._listener.start, daemon=True).start()
        elif action == "stop":
            self._listener.stop()
        else:
            return {"error": "Unknown action."}
        return {"ok": True}

    # ---------------------------------------------------------------- chat

    def send(self, text):
        if not self._ready():
            return {"error": "Haven is locked."}
        if not isinstance(text, str) or not text.strip():
            return {"error": "Type a message first."}
        text = text.strip()[:MAX_MESSAGE]
        with self._lock:
            if self._busy:
                return {"error": "Please wait for the reply to finish."}
            self._busy = True
        threading.Thread(target=self._reply, args=(text,), daemon=True).start()
        return {"ok": True}

    def _reply(self, text):
        try:
            for kind, payload in self._companion.respond(text):
                self._events.put({"type": kind, "text": payload})
        except Exception as e:   # keep the app alive whatever happens
            self._events.put({"type": "error", "text": f"Something went wrong: {e}"})
        finally:
            with self._lock:
                self._busy = False
            self._events.put({"type": "finished"})

    def poll(self):
        """Events since the last poll, with streamed pieces merged."""
        out = []
        for _ in range(1000):
            try:
                ev = self._events.get_nowait()
            except queue.Empty:
                break
            if ev["type"] == "token" and out and out[-1]["type"] == "token":
                out[-1]["text"] += ev["text"]
            else:
                out.append(ev)
        return out

    def new_conversation(self):
        if not self._ready() or self._busy:
            return {"error": "busy"}
        self._companion.new_session()
        return {"ok": True}

    # ----------------------------------------------------------- character

    def set_character(self, data):
        if not self._ready():
            return {"error": "Haven is locked."}
        if not isinstance(data, dict):
            return {"error": "Invalid character."}
        if data.get("id") == "custom":
            if self._teen():
                return {"error": TEEN_ONLY_ERROR}
            name, style = data.get("name"), data.get("style")
            if not isinstance(name, str) or not isinstance(style, str) \
                    or not name.strip() or not style.strip():
                return {"error": "Give your character a name and a few words about them."}
            c = characters.make_custom(name, style, data.get("color"), data.get("symbol"))
        else:
            c = next((p for p in characters.PRESETS if p.id == data.get("id")), None)
            if c is None:
                return {"error": "Unknown character."}
        self._companion.character = c
        self._settings["character"] = characters.to_dict(c)
        self._save()
        return {"character": characters.to_dict(c)}

    def describe_local(self, name):
        if not self._ready():
            return {"error": "Haven is locked."}
        if self._teen():
            return {"error": TEEN_ONLY_ERROR}
        try:
            return {"text": lookup.describe_local(self._client, name), "source": ""}
        except (lookup.LookupError_, OllamaError) as e:
            return {"error": str(e)}

    def search_online(self, name):
        if not self._ready():
            return {"error": "Haven is locked."}
        if self._teen():
            return {"error": TEEN_ONLY_ERROR}
        try:
            text, source = lookup.search_online(self._client, name)
            return {"text": text, "source": source}
        except (lookup.LookupError_, OllamaError) as e:
            return {"error": str(e)}

    # ------------------------------------------------------ look and feel

    def set_wallpaper(self, wall_id):
        if not self._ready() or wall_id not in WALLPAPERS:
            return {"error": "Unknown wallpaper."}
        self._settings["wallpaper"] = wall_id
        self._save()
        return self._wallpaper()

    def choose_wallpaper(self):
        if not self._ready():
            return {"error": "Haven is locked."}
        try:
            import webview
            result = self._window.create_file_dialog(
                webview.OPEN_DIALOG, allow_multiple=False,
                file_types=("Pictures (*.png;*.jpg;*.jpeg;*.gif;*.webp;*.bmp)",))
        except Exception as e:
            return {"error": f"Couldn't open the file picker: {e}"}
        if not result:
            return {"cancelled": True}
        path = result[0] if isinstance(result, (list, tuple)) else result
        return self._use_picture(path)

    def _use_picture(self, path):
        url = image_data_url(path)
        if not url:
            return {"error": "Couldn't use that picture. Try a PNG or JPG under 25 MB."}
        self._settings["wallpaper"] = "custom"
        self._settings["wallpaper_path"] = str(path)
        self._save()
        return {"id": "custom", "image": url}

    def set_theme(self, theme_id, color=None):
        if not self._ready():
            return {"error": "Haven is locked."}
        if theme_id == "custom":
            if not isinstance(color, str) or not _HEX.match(color):
                return {"error": "Invalid color."}
            self._settings["theme_color"] = color.upper()
        elif theme_id not in themes.THEMES:
            return {"error": "Unknown theme."}
        self._settings["theme"] = theme_id
        themes.apply(theme_id, self._settings.get("theme_color"))
        self._save()
        return self._theme()

    # ---------------------------------------------------------------- mood

    def moods(self):
        if not self._ready():
            return []
        return self._vault.moods(limit=90)

    def add_mood(self, score, note="", habits=None):
        if not self._ready():
            return {"error": "Haven is locked."}
        if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 10:
            return {"error": "Pick a number from 1 to 10."}
        note = note if isinstance(note, str) else ""
        habits = habits if isinstance(habits, list) else []
        habits = sorted({h for h in habits if isinstance(h, str) and h in insights.HABITS})
        self._vault.add_mood(score, note.strip()[:MAX_NOTE], habits)
        return {"ok": True}

    def insights(self):
        if not self._ready():
            return []
        return insights.build(self._vault.moods(limit=120), self._vault.practice(),
                              self._vault.checkins())

    # ------------------------------------------------------------ practice

    def exercises(self):
        if not self._ready():
            return []
        return exercises.EXERCISES

    def practice_stats(self):
        if not self._ready():
            return {}
        return insights.practice_stats(self._vault.practice())

    def safety_check(self, text):
        """Check something typed in an exercise for crisis signs. The text is not stored."""
        if not self._ready() or not isinstance(text, str):
            return {"crisis": None}
        risk = assess(text[:MAX_MESSAGE])
        if risk.level is Level.CRISIS:
            self._record_crisis()
            return {"crisis": crisis_message(self._helplines, risk.category, teen=self._teen())}
        return {"crisis": None}

    def complete_exercise(self, exercise_id, helpful=None):
        if not self._ready():
            return {"error": "Haven is locked."}
        if not isinstance(exercise_id, str) or exercise_id not in exercises.BY_ID:
            return {"error": "Unknown exercise."}
        if not (helpful is None or (isinstance(helpful, int) and not isinstance(helpful, bool)
                                    and 1 <= helpful <= 5)):
            return {"error": "Rate from 1 to 5."}
        self._vault.add_practice(exercise_id, helpful)
        stats = insights.practice_stats(self._vault.practice())
        count = stats["counts"].get(exercise_id, 0)
        return {"stats": stats, "count": count, "level": exercises.level(count)}

    # ------------------------------------------------------------ check-ins

    def questionnaires(self):
        if not self._ready():
            return []
        history = self._vault.checkins()
        out = checkins.public()
        for q in out:
            q["next"] = insights.next_checkin(history, q["id"])
        return out

    def submit_checkin(self, kind, answers):
        if not self._ready():
            return {"error": "Haven is locked."}
        if not checkins.validate(kind, answers):
            return {"error": "Please answer every question."}
        result = checkins.score(kind, answers)
        self._vault.add_checkin(kind, answers, result["total"])
        if result["crisis"]:
            self._record_crisis()
            result["crisis_text"] = crisis_message(self._helplines, teen=self._teen())
        return result

    def checkin_history(self):
        if not self._ready():
            return []
        return [{"ts": h["ts"], "kind": h["kind"], "total": h["total"]}
                for h in self._vault.checkins()]

    def brain(self):
        if not self._ready():
            return []
        return brain.CARDS

    # ------------------------------------------------------------- library

    def library(self):
        if not self._ready():
            return []
        out = []
        for n in self._kb.notes:
            level, color = evidence_level(n.evidence)
            first = re.split(r"(?<=[.!?])\s", n.body.strip(), maxsplit=1)[0]
            out.append({"title": n.title, "evidence": n.evidence, "level": level, "color": color,
                        "sources": [s.strip() for s in n.sources.split(";") if s.strip()],
                        "body": n.body, "summary": first})
        return out

    def library_search(self, query):
        if not self._ready() or not isinstance(query, str):
            return []
        hits = self._kb.search(query[:100], k=len(self._kb.notes), min_score=0.5)
        index = {id(n): i for i, n in enumerate(self._kb.notes)}
        return [index[id(n)] for n in hits]

    # ---------------------------------------------------------------- data

    # ---------------------------------------------------------- safety plan

    def get_safety_plan(self):
        if not self._ready():
            return {"error": "Haven is locked."}
        plan = safetyplan.clean(self._settings.get("safety_plan") or {}) or {}
        return {"plan": plan, "steps": [{"key": k, "title": t, "hint": h}
                                        for k, t, h in safetyplan.STEPS]}

    def save_safety_plan(self, plan):
        if not self._ready():
            return {"error": "Haven is locked."}
        cleaned = safetyplan.clean(plan)
        if cleaned is None:
            return {"error": "Couldn't save the plan."}
        self._settings["safety_plan"] = cleaned
        self._save()
        self._companion.safety_plan = cleaned
        return {"ok": True, "plan": cleaned}

    def delete_all(self):
        if self._busy:
            return {"ok": False, "error": "Please wait for the reply to finish."}
        self._companion = None
        self._vault.wipe()
        return {"ok": True}

    def quit(self):
        if self._window is not None:
            self._window.destroy()
        return {"ok": True}


def run():
    import webview

    api = Api()
    window = webview.create_window(
        "Haven — private support companion", html=build_html(), js_api=api,
        width=1120, height=780, min_size=(380, 560), background_color="#F4F2EE",
        text_select=True)
    api._window = window
    webview.start(private_mode=True, debug=False)
    api._vault.close()
