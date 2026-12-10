"""Standard self-check questionnaires: PHQ-9 (low mood), GAD-7 (anxiety), WHO-5 (wellbeing).

These are SCREENING tools, not diagnoses. Wording and scoring follow the published versions.
PHQ-9 and GAD-7: developed by Drs. Robert L. Spitzer, Janet B.W. Williams, Kurt Kroenke and
colleagues, with an educational grant from Pfizer Inc. No permission required to reproduce,
translate, display or distribute.
WHO-5: (c) World Health Organization 2024, licensed CC BY-NC-SA 3.0 IGO (NON-COMMERCIAL use
only; if Haven is ever sold, WHO-5 must be removed or licensed separately).
"""

FREQ = [("Not at all", 0), ("Several days", 1), ("More than half the days", 2),
        ("Nearly every day", 3)]
WHO_FREQ = [("All of the time", 5), ("Most of the time", 4), ("More than half of the time", 3),
            ("Less than half of the time", 2), ("Some of the time", 1), ("At no time", 0)]

QUESTIONNAIRES = {
    "phq9": {
        "title": "Mood check (PHQ-9)",
        "about": "Nine questions about low mood over the last two weeks. Used by doctors worldwide.",
        "stem": "Over the last 2 weeks, how often have you been bothered by any of the following problems?",
        "items": [
            "Little interest or pleasure in doing things",
            "Feeling down, depressed, or hopeless",
            "Trouble falling or staying asleep, or sleeping too much",
            "Feeling tired or having little energy",
            "Poor appetite or overeating",
            "Feeling bad about yourself — or that you are a failure or have let yourself or "
            "your family down",
            "Trouble concentrating on things, such as reading the newspaper or watching television",
            "Moving or speaking so slowly that other people could have noticed? Or the opposite "
            "— being so fidgety or restless that you have been moving around a lot more than usual",
            "Thoughts that you would be better off dead or of hurting yourself in some way",
        ],
        "options": FREQ,
        "max": 27,
        "higher_is": "worse",
        "bands": [(0, "Minimal"), (5, "Mild"), (10, "Moderate"), (15, "Moderately severe"),
                  (20, "Severe")],
        "credit": "PHQ-9 © Pfizer Inc. Developed by Drs. Spitzer, Williams, Kroenke and "
                  "colleagues. No permission required to reproduce.",
    },
    "gad7": {
        "title": "Anxiety check (GAD-7)",
        "about": "Seven questions about worry and anxiety over the last two weeks.",
        "stem": "Over the last 2 weeks, how often have you been bothered by the following problems?",
        "items": [
            "Feeling nervous, anxious or on edge",
            "Not being able to stop or control worrying",
            "Worrying too much about different things",
            "Trouble relaxing",
            "Being so restless that it is hard to sit still",
            "Becoming easily annoyed or irritable",
            "Feeling afraid as if something awful might happen",
        ],
        "options": FREQ,
        "max": 21,
        "higher_is": "worse",
        "bands": [(0, "Minimal"), (5, "Mild"), (10, "Moderate"), (15, "Severe")],
        "credit": "GAD-7 © Pfizer Inc. Developed by Drs. Spitzer, Williams, Kroenke and "
                  "colleagues. No permission required to reproduce.",
    },
    "who5": {
        "title": "Wellbeing check (WHO-5)",
        "about": "Five quick questions about how well you've been feeling over the last two weeks.",
        "stem": "Over the last two weeks:",
        "items": [
            "I have felt cheerful and in good spirits",
            "I have felt calm and relaxed",
            "I have felt active and vigorous",
            "I woke up feeling fresh and rested",
            "My daily life has been filled with things that interest me",
        ],
        "options": WHO_FREQ,
        "max": 25,
        "higher_is": "better",
        "bands": [(0, "Low wellbeing"), (13, "Good wellbeing")],
        "credit": "WHO-5 © World Health Organization 2024, CC BY-NC-SA 3.0 IGO. "
                  "Not endorsed by WHO.",
    },
}

SELF_HARM_ITEM = 8   # PHQ-9 question 9 (zero-based)


def public() -> list[dict]:
    """Questionnaire definitions for the screen."""
    return [{"id": k, "title": q["title"], "about": q["about"], "stem": q["stem"],
             "items": q["items"], "options": [{"label": l, "value": v} for l, v in q["options"]],
             "credit": q["credit"]} for k, q in QUESTIONNAIRES.items()]


def validate(kind, answers) -> bool:
    q = QUESTIONNAIRES.get(kind) if isinstance(kind, str) else None
    if q is None or not isinstance(answers, list) or len(answers) != len(q["items"]):
        return False
    allowed = {v for _l, v in q["options"]}
    return all(isinstance(a, int) and not isinstance(a, bool) and a in allowed for a in answers)


def score(kind: str, answers: list[int]) -> dict:
    """Total, band and a plain-language message. Call validate() first."""
    q = QUESTIONNAIRES[kind]
    total = sum(answers)
    band = [label for cut, label in q["bands"] if total >= cut][-1]
    result = {"kind": kind, "title": q["title"], "total": total, "max": q["max"], "band": band,
              "higher_is": q["higher_is"], "crisis": False}
    if kind == "who5":
        pct = total * 4
        result["percent"] = pct
        if pct < 50:
            msg = (f"Your wellbeing score is {pct} out of 100. Below 50 suggests your wellbeing "
                   "has been low lately. It may help to also try the Mood check (PHQ-9) and to "
                   "talk with a doctor or someone you trust.")
        else:
            msg = (f"Your wellbeing score is {pct} out of 100. That's in the healthy range. "
                   "Keep doing what helps you.")
    else:
        topic = "low mood" if kind == "phq9" else "anxiety"
        msg = f"Your score is {total} out of {q['max']}: {band.lower()} {topic}."
        if total >= 10:
            msg += (" A score of 10 or more usually means it's worth talking to a doctor or "
                    "counselor. Support really helps, and you don't have to wait until it gets worse.")
        elif total >= 5:
            msg += " Keep an eye on it, use what helps, and check again in two weeks."
        else:
            msg += " That's in the lowest range."
    if kind == "phq9" and answers[SELF_HARM_ITEM] > 0:
        result["crisis"] = True
        msg += (" You also said you've had thoughts of being better off dead or of hurting "
                "yourself. That matters, and you deserve support from a real person: please "
                "reach out to a helpline or someone you trust today.")
    result["message"] = msg + " This is a screening, not a diagnosis."
    return result
