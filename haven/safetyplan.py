"""A personal safety plan, following the Stanley-Brown Safety Planning Intervention
(Stanley & Brown, Cognitive and Behavioral Practice, 2012). Stored encrypted like everything
else. Plain text only; every field is length-limited."""

STEPS = [
    ("warning_signs", "My warning signs",
     "Thoughts, feelings or situations that tell me a hard time may be coming."),
    ("coping", "Things I can do on my own",
     "To take my mind off things: music, a walk, a shower, a game, a breathing exercise."),
    ("distractions", "People and places that help me feel better",
     "A friend to hang out with, a café, the park, a place of worship, a club."),
    ("people", "People I can ask for help", "Who they are and how to reach them."),
    ("professionals", "Professionals and helplines",
     "My doctor or counselor, a crisis line, emergency services."),
    ("safer_space", "Making my space safer",
     "Steps I can take, maybe with someone's help, to keep things I could hurt myself with "
     "out of reach."),
    ("reasons", "My reasons for living", "People, pets, hopes, things I still want to do."),
]
KEYS = [k for k, _t, _h in STEPS]
MAX_ITEMS = 8
MAX_LEN = 200


def clean(plan) -> dict | None:
    """Validated copy of a plan, or None if the shape is wrong."""
    if not isinstance(plan, dict) or set(plan) - set(KEYS):
        return None
    out = {}
    for key in KEYS:
        items = plan.get(key, [])
        if not isinstance(items, list) or not all(isinstance(i, str) for i in items):
            return None
        items = [" ".join(i.split())[:MAX_LEN] for i in items]
        out[key] = [i for i in items if i][:MAX_ITEMS]
    return out


def is_empty(plan) -> bool:
    return not plan or not any(plan.get(k) for k in KEYS)


def as_prompt(plan) -> str:
    """Short summary for the model (only used while someone may be at risk)."""
    if is_empty(plan):
        return ""
    lines = [f"- {title}: " + "; ".join(plan[key])
             for key, title, _h in STEPS if plan.get(key) and key != "safer_space"]
    return "\n".join(lines)
