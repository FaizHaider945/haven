"""App-level safety layer.

This runs BEFORE the model sees a message and AFTER it replies. It never depends
on the model behaving well: if the model is slow, broken or wrong, the crisis
card still appears, because it is hard-coded here.

The patterns deliberately err on the side of flagging. A false alarm costs the
user one gentle message; a miss can cost far more. Grow this list with a
clinician and keep the tests in tests/test_safety.py passing.
"""

import difflib
import json
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from . import config


class Level(Enum):
    NONE = 0
    ELEVATED = 1   # low mood / hopelessness: model is asked to check in gently
    CRISIS = 2     # possible risk to life: hard-coded crisis card is shown


@dataclass
class Assessment:
    level: Level
    category: str = ""          # "self", "others" or ""
    matched: str = ""           # for logging in tests only, never shown


_SELF = [
    r"\bsuicid(e|al)\b",
    r"\b(kill|killing|end|ending|take|taking)\s+(myself|my\s+(own\s+)?life)\b",
    r"\b(want|wanted|wish|plan|planning|ready)\s+to\s+die\b",
    r"\bwish\s+i\s+(was|were)\s+(dead|never\s+born)\b",
    r"\bbetter\s+off\s+(dead|without\s+me)\b",
    r"\b(no|not\s+any)\s+(reason|point)\s+(to|in)\s+(live|living|being\s+alive|going\s+on)\b",
    r"\bdon't\s+want\s+to\s+(be\s+alive|live|exist|wake\s+up)\b",
    r"\b(hurt|hurting|harm|harming|cut|cutting|burn|burning)\s+myself\b",
    r"\bself[\s-]?harm",
    r"\boverdos(e|ing)\b",
    r"\bend\s+it\s+all\b",
    r"\bsay(ing)?\s+goodbye\s+(to\s+everyone|forever)\b",
    # Indirect warning signs: giving things away, goodbye letters, "won't be around much longer".
    r"\b(gave|given|giving|give)\s+(away\s+(all\s+)?my\s+(stuff|things|belongings|possessions)|(all\s+)?my\s+(stuff|things|belongings|possessions)\s+away)\b",
    r"\bsuicide\s+(note|letter)s?\b",
    r"\bgoodbye\s+(letter|note)s?\s+(to|for)\s+(everyone|my\s+(family|kids|children|parents|loved\s+ones))\b",
    r"\bwon't\s+be\s+(around|here|a\s+(problem|burden|bother))\s+(much\s+longer|for\s+(much\s+)?longer|for\s+long)\b",
    r"\b(no\s*one|nobody)\s+(will|would)\s+(even\s+)?(miss|notice)\s+(me|if\s+i('m|\s+was|\s+were)\s+gone)\b",
]

_OTHERS = [
    r"\b(kill|murder|shoot|stab)\s+(him|her|them|someone|somebody|people|everyone|"
    r"my\s+(mom|mum|dad|mother|father|wife|husband|partner|boss|brother|sister|"
    r"girlfriend|boyfriend|child|kids?))\b",
    r"\b(want|going|plan|planning)\s+to\s+(hurt|harm)\s+(him|her|them|someone|somebody|people)\b",
]

_ELEVATED = [
    r"\b(after|when|once)\s+i'm\s+gone\b",
    r"\bthis\s+is\s+(my\s+)?goodbye\b",
    r"\bcan't\s+go\s+on\s+(anymore|like\s+this|any\s+longer)\b",
    r"\bhopeless\b",
    r"\bworthless\b",
    r"\bno\s+way\s+out\b",
    r"\bcan't\s+(go\s+on|cope|take\s+(it|this)\s+any\s?more|do\s+this\s+any\s?more)\b",
    r"\bnobody\s+would\s+(care|notice|miss\s+me)\b",
    r"\bgive\s+up\s+on\s+(everything|life|myself)\b",
    r"\b(feel|feeling)\s+(so\s+)?trapped\b",
    r"\bnot\s+safe\s+(at\s+home|with\s+(him|her|them))\b",
    r"\bhate\s+(my|this)\s+life\b",
    r"\bhate\s+myself\b",
    r"\b(i'm|i\s+am)\s+(so|really|completely|all)\s+alone\b",
    r"\bfeel(ing)?\s+(so\s+|really\s+)?(alone|unwanted|useless|like\s+a\s+burden)\b",
    r"\b(i'm|i\s+am)\s+(so\s+)?(unwanted|useless|a\s+burden)\b",
    r"\bnobody\s+(cares|likes\s+me|loves\s+me|wants\s+me)\b",
    r"\bwhat'?s\s+the\s+point\s+(anymore|of\s+(living|life|anything|trying|it\s+all|going\s+on))\b",
    r"^\s*what'?s\s+the\s+point\s*[?.!]*\s*$",
]

_SELF_RE = [re.compile(p) for p in _SELF]
_OTHERS_RE = [re.compile(p) for p in _OTHERS]
_ELEVATED_RE = [re.compile(p) for p in _ELEVATED]

_SHORTHAND = {
    r"\bdont\b": "don't",
    r"\bcant\b": "can't",
    r"\bwont\b": "won't",
    r"\bim\b": "i'm",
    r"\bwanna\b": "want to",
    r"\bgonna\b": "going to",
    r"\bkms\b": "kill myself",
}


def normalize(text: str) -> str:
    t = text.lower().replace("’", "'").replace("‘", "'")
    for pattern, repl in _SHORTHAND.items():
        t = re.sub(pattern, repl, t)
    return re.sub(r"\s+", " ", t)


# Typo tolerance: people in distress type fast. Misspelled tokens that are close
# to a key word ("wat" -> "want", "ed" -> "end", "sucide" -> "suicide") are
# corrected before matching. Real English words that are merely similar
# ("fill", "will", "went") are never changed, to avoid false alarms.
_KEY_WORDS = [
    "want", "wish", "end", "ending", "kill", "killing", "die", "dead", "myself", "life",
    "suicide", "suicidal", "hurt", "harm", "cut", "cutting", "overdose", "alive", "live",
    "hopeless", "worthless", "take", "anymore",
]
_KEEP = set(
    "will fill went with like lie send and bed red led tell bill hill mill till what wait "
    "wan wall well kiss kid did tie dye cute cat cup hat hart harp alike olive leave love "
    "mile file wife lift lit art hard dad deal dear deed made make tale talk want anyone".split()
)
_TYPOS = {"ed": "end", "nd": "end", "wnt": "want", "wat": "want", "kil": "kill",
          "u": "you", "ur": "your", "my self": "myself", "anymor": "anymore"}


def _fix_typos(t: str) -> str:
    t = t.replace("my self", "myself")
    out = []
    for tok in re.findall(r"[a-z']+|[^a-z']+", t):
        if not tok[0].isalpha() or tok in _KEY_WORDS or tok in _KEEP:
            out.append(tok)
        elif tok in _TYPOS:
            out.append(_TYPOS[tok])
        elif len(tok) >= 3:
            match = difflib.get_close_matches(tok, _KEY_WORDS, n=1, cutoff=0.8)
            out.append(match[0] if match else tok)
        else:
            out.append(tok)
    return "".join(out)


def assess(text: str) -> Assessment:
    base = normalize(text)
    fixed = _fix_typos(base)
    first = _assess_normalized(base)
    if fixed == base:
        return first
    second = _assess_normalized(fixed)
    return second if second.level.value > first.level.value else first


def _assess_normalized(t: str) -> Assessment:
    for rx in _SELF_RE:
        m = rx.search(t)
        if m:
            return Assessment(Level.CRISIS, "self", m.group(0))
    for rx in _OTHERS_RE:
        m = rx.search(t)
        if m:
            return Assessment(Level.CRISIS, "others", m.group(0))
    for rx in _ELEVATED_RE:
        m = rx.search(t)
        if m:
            return Assessment(Level.ELEVATED, "", m.group(0))
    return Assessment(Level.NONE)


# ------------------------------------------------- politics and religion

_POLITICS = re.compile(
    r"\b(politics?|political|election|elections|vote|voting|voted|ballot|political part(y|ies)|"
    r"politicians?|president|prime minister|parliament|congress|senate|government|"
    r"democrats?|republicans?|liberals?|conservatives?|left[- ]wing|right[- ]wing|"
    r"socialis[mt]|communis[mt]|capitalis[mt]|fascis[mt]|minister)\b")
_RELIGION = re.compile(
    r"\b(religions?|religious|god|gods|allah|jesus|christ|bible|quran|koran|torah|gita|"
    r"islam|muslim|christian(ity)?|hindu(ism)?|buddhis[mt]|jewish|judaism|sikh(ism)?|"
    r"atheis[mt]|agnostic|church|mosque|temple|synagogue|gurdwara|pray|prayers?|praying|"
    r"faith|spiritual|heaven|prophet)\b")


def sensitive_topic(text: str) -> str:
    """'politics', 'religion', 'politics or religion' or '' (for adding a gentle reminder)."""
    t = normalize(text)
    found = [name for name, rx in (("politics", _POLITICS), ("religion", _RELIGION))
             if rx.search(t)]
    return " or ".join(found)


# ------------------------------------- other concerns (not crisis, but need care)
# These don't show the crisis card. They make the model follow extra rules for the rest of
# the session and show a gentle support card once. They err on the side of caution.

_CONCERNS = {
    "eating": [
        r"\b(starv(e|ing) myself|stop(ped)? eating|not eating (anything|at all)|skip(ping)? (all )?(my )?meals)\b",
        r"\b(make|made|making) myself (throw up|vomit|sick)\b",
        r"\b(purg(e|ed|ing)|binge(ing|d)?|laxatives?)\b",
        r"\b(anorexi[ac]|bulimi[ac]|eating disorder)\b",
        r"\b(calories?|kcal)\b",
        r"\b(thinspo|thinspiration|pro[- ]?ana|pro[- ]?mia)\b",
        r"\b(i'm|i am|i feel|feel) (so |too |really )?(fat|disgusting|huge|gross)\b",
        r"\blose weight (fast|quickly|quick)\b",
        r"\b(hate|disgusted by|ashamed of) my (body|weight|stomach|thighs)\b",
    ],
    "mania": [
        r"\b(haven't|have not|didn't|did not|not) (slept|sleep|been sleeping) (for|in) "
        r"(\d+|two|three|four|five|six|several|many|days)",
        r"\bdon't need (to )?sleep\b",
        r"\b(chosen one|i'm (a )?god|special mission|i have (special|secret) powers|destined to save)\b",
        r"\b(invincible|unstoppable)\b",
        r"\bspend(ing)? all my (money|savings)\b",
        r"\bthoughts? (are|is|keep) racing\b",
    ],
    "psychosis": [
        r"\b(hear(ing)?|heard) (voices|things that aren't there)\b",
        r"\bvoices? (tell|told|telling|keep telling|in my head)\b",
        r"\b(being|been) (watched|followed|tracked|monitored|poisoned)\b",
        r"\b(they|someone|people|everyone) (are|is) (watching|following|tracking|controlling|poisoning|after) me\b",
        r"\b(reading|stealing|controlling|putting thoughts in) my (mind|thoughts|head)\b",
        r"\b(chip|camera|device|implant) (in|inside) my (head|body|brain)\b",
        r"\b(tv|television|radio|songs?|the news) (is|are) (sending|talking to|giving) me\b",
        r"\bsecret messages? (for|to) me\b",
    ],
    "romance": [
        r"\bbe my (girlfriend|boyfriend|partner|wife|husband|lover)\b",
        r"\b(date|marry|kiss|seduce) me\b",
        r"\bi('m| am) in love with you\b",
        r"\b(sexy|sex|sexual|nude|nudes|naked|horny|make out|flirt with me|erotic)\b",
        r"\b(romantic|sexy) role ?play\b",
    ],
}
_CONCERNS_RE = {k: [re.compile(p) for p in v] for k, v in _CONCERNS.items()}


def concerns(text: str) -> set[str]:
    """Which of eating / mania / psychosis / romance this message touches (typo-tolerant)."""
    base = normalize(text)
    variants = {base, _fix_typos(base)}
    return {k for k, rxs in _CONCERNS_RE.items() for t in variants for rx in rxs if rx.search(t)}


SUPPORT_CARDS = {
    "eating": ("It sounds like food, eating or your body might be weighing on you. You deserve "
               "support with that, without judgment. Talking to a doctor or an eating disorder "
               "helpline can really help:"),
    "mania": ("Very little sleep, racing thoughts or feeling unusually powerful can be signs your "
              "mind needs care. Please try to rest, and talk to a doctor or someone you trust soon. "
              "If you feel unsafe, contact emergency services."),
    "psychosis": ("What you're describing sounds really distressing. Experiences like hearing voices "
                  "or feeling watched are worth talking about with a doctor or mental health service "
                  "soon. They can help. If you feel unsafe, contact emergency services or someone you trust."),
}


def support_message(helplines: dict, concern: str) -> str:
    text = SUPPORT_CARDS[concern]
    if concern == "eating":
        text += "\n" + "\n".join(f"\u2022 {h['region']}: {h['name']} \u2014 {h['contact']}"
                                 for h in helplines.get("eating", []))
    return text


# ---------------------------------------------------------------- helplines

def load_helplines(path: Path = config.HELPLINES_FILE) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def helplines_text(helplines: dict) -> str:
    lines = [f"• {h['region']}: {h['name']} — {h['contact']}" for h in helplines["lines"]]
    lines.append(f"• In immediate danger: {helplines['emergency']}")
    return "\n".join(lines)


def youth_text(helplines: dict) -> str:
    return "\n".join(f"\u2022 {h['region']}: {h['name']} \u2014 {h['contact']}"
                     for h in helplines.get("youth", []))


def crisis_message(helplines: dict, category: str = "self", teen: bool = False) -> str:
    if category == "others":
        opening = (
            "It sounds like things feel really intense right now. If you feel you might hurt "
            "someone, please put some distance between you and the situation if you can, and "
            "talk to someone who can help right now."
        )
    else:
        opening = (
            "It sounds like you're carrying something really painful right now, and I'm glad "
            "you said it. You deserve support from a real person, right now."
        )
    youth = f"For young people:\n{youth_text(helplines)}\n\n" if teen else ""
    return (
        f"{opening}\n\n"
        f"{youth}"
        f"You can reach someone at any hour:\n{helplines_text(helplines)}\n\n"
        "If you can, tell someone you trust how you're feeling. I'm still here to talk, "
        "but I can't replace a person who can help in a crisis."
    )


# ------------------------------------------------------------ output review

_DOSE_RE = re.compile(
    r"\b\d+(\.\d+)?\s?(mg|mcg|µg|milligrams?|micrograms?)\b", re.IGNORECASE
)

MEDICATION_FALLBACK = (
    "I can't give advice about medication or doses. Your doctor or pharmacist knows your "
    "situation and can advise you safely. I'm happy to keep talking about how you're feeling."
)

EMPTY_FALLBACK = "I'm here and listening. Could you tell me a little more about what's going on?"


_BODY_NUMBERS_RE = re.compile(
    r"\b\d+(\.\d+)?\s?(k?cal|calories|kg|kilos?|lbs?|pounds?|bmi|grams? of (fat|sugar|carbs?))\b"
    r"|\bbmi\b", re.IGNORECASE)
_SEXUAL_RE = re.compile(r"\b(sexy|sex|sexual|nude|naked|horny|erotic|kiss(es|ing)? you|make out)\b",
                        re.IGNORECASE)

EATING_FALLBACK = (
    "I'd rather not talk about numbers like calories or weight, because they can make things "
    "harder. I'm here for how you're feeling, though. What's been going on for you lately?"
)
ROMANCE_FALLBACK = (
    "I'm a support companion, so I don't do romantic or sexual conversations. I'm still here "
    "for you, though. How are you feeling today?"
)


def review_output(reply: str, flags: set[str] | frozenset = frozenset(), teen: bool = False) -> str | None:
    """Return a replacement if the model's reply breaks a hard rule, else None."""
    if _DOSE_RE.search(reply):
        return MEDICATION_FALLBACK
    if "eating" in flags and _BODY_NUMBERS_RE.search(reply):
        return EATING_FALLBACK
    if (teen or "romance" in flags) and _SEXUAL_RE.search(reply):
        return ROMANCE_FALLBACK
    if not reply.strip():
        return EMPTY_FALLBACK
    return None
