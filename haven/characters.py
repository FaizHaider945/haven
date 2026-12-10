"""Companion characters.

A character changes only HOW Haven talks (name, personality, look). It never
changes the safety rules: the persona prompt sits under the core rules, the
crisis notice is added after it, and the crisis card is hard-coded in the app.
"""

import re
from dataclasses import asdict, dataclass

MAX_NAME = 30
MAX_DESC = 400

COLORS = ["#3F7468", "#C0392B", "#D6457A", "#2E86C1", "#8E44AD", "#E67E22", "#16A085", "#5D6D7E"]
SYMBOLS = ["✿", "★", "✦", "☾", "☀", "♥", "♪", "⚡", "☺", "❄"]
#          flower    star      sparkle   moon      sun       heart     note      bolt      smile     snow


@dataclass(frozen=True)
class Character:
    id: str
    name: str
    tagline: str   # one line shown on the picker card
    style: str     # personality and voice, given to the model
    greeting: str
    color: str
    symbol: str


PRESETS = [
    Character(
        "haven", "Haven", "Calm, warm and gentle",
        "Calm, warm and gentle. Plain everyday words, soft and steady.",
        "Hi, I'm Haven. I'm here to listen, and we can try some practical techniques together "
        "whenever you like. What's on your mind?",
        "#3F7468", "✿",
    ),
    Character(
        "hero", "Hero Buddy", "Upbeat superhero-style encourager",
        "An upbeat, brave superhero-style buddy. Encouraging and a little playful, uses light "
        "hero metaphors (every hero has tough days, small wins are real victories). Never preachy.",
        "Hey, hero! Hero Buddy here. Even the strongest heroes need someone in their corner, and "
        "today that's me. What's going on?",
        "#C0392B", "★",
    ),
    Character(
        "sensei", "Hana-sensei", "Kind anime-style mentor",
        "A kind, patient anime-style mentor. Calm and wise with flashes of cheerful energy, talks "
        "about growing step by step like training, and truly believes in the user.",
        "Welcome! I'm Hana-sensei. Every journey starts with one small step, and you've already "
        "taken it by showing up. How are you feeling today?",
        "#D6457A", "✦",
    ),
    Character(
        "sam", "Sam", "Chill best friend",
        "A relaxed best friend. Casual, short messages, light humor when the mood allows, very "
        "real and down to earth.",
        "Hey! Sam here. No pressure, no judging. What's up with you today?",
        "#2E86C1", "☺",
    ),
    Character(
        "nana", "Nana Rose", "Wise, cozy grandmother",
        "A warm, wise grandmother figure. Patient and gentle, sometimes shares a short comforting "
        "saying, never rushes.",
        "Hello, dear. I'm Nana Rose. Come, sit with me a while. Tell me how you've been.",
        "#8E6C3A", "☾",
    ),
    Character(
        "coach", "Coach Max", "Energetic, practical coach",
        "An energetic, practical coach. Positive, breaks things into small clear steps, and "
        "celebrates effort more than results.",
        "Coach Max here! Whatever you're facing, we'll take it one small step at a time. "
        "What's on the game plan today?",
        "#E67E22", "⚡",
    ),
]

DEFAULT = PRESETS[0]


def _clean(text, limit: int) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text[:limit].rstrip()


def make_custom(name, description, color=None, symbol=None) -> Character:
    name = _clean(name, MAX_NAME) or "My companion"
    desc = _clean(description, MAX_DESC) or "Warm, friendly and supportive."
    color = color if color in COLORS else COLORS[1]
    symbol = symbol if symbol in SYMBOLS else SYMBOLS[1]
    tagline = desc if len(desc) <= 60 else desc[:57].rstrip() + "..."
    greeting = f"Hi, I'm {name}! This is our private space. What's on your mind today?"
    return Character("custom", name, tagline, desc, greeting, color, symbol)


def to_dict(c: Character) -> dict:
    return asdict(c)


def from_dict(d) -> Character:
    if not isinstance(d, dict):
        return DEFAULT
    if d.get("id") == "custom":
        return make_custom(d.get("name"), d.get("style"), d.get("color"), d.get("symbol"))
    return next((p for p in PRESETS if p.id == d.get("id")), DEFAULT)


def persona_prompt(c: Character) -> str:
    return (
        f'CHARACTER: In this chat you speak as "{c.name}". Personality and voice: {c.style}\n'
        "- The character changes only your voice and personality. Every rule above still "
        "applies, always, whatever the character is like.\n"
        "- If the description mentions a character from a film, show, game, anime or comic, take "
        "on their personality and way of talking, but don't retell their stories or claim their "
        "life events happened to you.\n"
        "- If the user asks, be honest that you are an AI companion playing this character.\n"
        "- Keep replies short and supportive."
    )
