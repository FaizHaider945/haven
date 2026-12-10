"""Help the user describe a character from just a name.

Two ways, both ending with the user reviewing and editing the text:
- describe_local(): the AI on this computer writes it from what it already knows (offline).
- search_online(): fetch a short summary from Wikipedia, then the local AI turns it into a
  personality description. Only the character NAME is sent, and only after the user agrees.
  Conversations never go online.
"""

import json
import re
import urllib.parse
import urllib.request

from . import config
from .characters import MAX_DESC

WIKI_API = "https://en.wikipedia.org/w/api.php"
WIKI_SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/"
USER_AGENT = "HavenCompanion/0.2 (offline self-help app; character lookup)"
MAX_NAME = 60


class LookupError_(Exception):
    """Something the user should see, in plain words."""


def clean_name(name: str) -> str:
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    return name[:MAX_NAME]


_PROMPT = (
    'Character: "{name}"\n{facts}\n'
    "In 2-3 short, simple sentences, describe this character's personality and way of talking, "
    "so a kind, supportive companion can speak in their style. Describe personality and speaking "
    "style only, not their story, powers or plot. Write it like: \"Funny and brave, ...\". "
    "{unknown}"
)


def _ask_model(client, name: str, facts: str = "") -> str:
    facts_block = f"Facts from Wikipedia (may be incomplete):\n{facts}\n" if facts else ""
    unknown = ("If you don't know this character, reply with exactly: UNKNOWN"
               if not facts else "")
    messages = [
        {"role": "system", "content": "You write short character notes for a supportive chat "
                                      "companion app. Reply with the description only."},
        {"role": "user", "content": _PROMPT.format(name=name, facts=facts_block, unknown=unknown)},
    ]
    text = "".join(client.chat_stream(messages)).strip()
    return tidy(text)


def tidy(text: str) -> str:
    """Clean a model reply into a description, or '' if the model didn't know."""
    text = text.strip().strip('"').strip()
    if not text or text.upper().startswith("UNKNOWN") or "UNKNOWN" == text.upper().rstrip("."):
        return ""
    text = re.sub(r"^(sure|here('s| is)[^:]*:)\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip().strip('"\u201c\u201d').strip()
    if len(text) > MAX_DESC:
        cut = text[:MAX_DESC]
        text = cut[: cut.rfind(".") + 1] or cut
    return text


def describe_local(client, name: str) -> str:
    """Offline. Returns '' if the local AI doesn't know the character."""
    name = clean_name(name)
    if not name:
        raise LookupError_("Type the character's name first.")
    return _ask_model(client, name)


MAX_RESPONSE = 512 * 1024


def _get_json(url: str, timeout: float = 10):
    """GET a small JSON document. Refuses anything that isn't http(s) or is too big."""
    if not url.startswith(("https://", "http://127.0.0.1")):
        raise ValueError("refusing a non-HTTPS address")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE:
        raise ValueError("response too large")
    return json.loads(data.decode("utf-8"))


def wiki_summary(name: str, api: str = WIKI_API, summary: str = WIKI_SUMMARY):
    """Return (title, extract, page_url) for the best Wikipedia match, or None."""
    if not config.ALLOW_ONLINE_LOOKUP:
        raise LookupError_("Online search is turned off on this computer.")
    name = clean_name(name)
    if not name:
        raise LookupError_("Type the character's name first.")
    try:
        title = None
        for query in (f"{name} character", name):
            params = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": query,
                                             "srlimit": 1, "format": "json", "utf8": 1})
            hits = _get_json(f"{api}?{params}").get("query", {}).get("search", [])
            if hits:
                title = hits[0]["title"]
                break
        if not title:
            return None
        page = _get_json(summary + urllib.parse.quote(title.replace(" ", "_"), safe=""))
    except (OSError, ValueError) as e:
        raise LookupError_("Couldn't reach Wikipedia. Check your internet connection, or use "
                           "'Fill in with AI' instead, which works offline.") from e
    extract = re.sub(r"\s+", " ", page.get("extract", "")).strip()[:900]
    if not extract:
        return None
    url = page.get("content_urls", {}).get("desktop", {}).get("page", "")
    return page.get("title", title), extract, url


def search_online(client, name: str, **wiki_kw):
    """Returns (description, source_title) or ('', '') if nothing was found."""
    found = wiki_summary(name, **wiki_kw)
    if not found:
        return "", ""
    title, extract, _url = found
    return _ask_model(client, clean_name(name), facts=extract), title
