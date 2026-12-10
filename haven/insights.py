"""Private insights, computed only on this computer from the user's own entries.

They show PATTERNS, not proof: a better mood on walking days could also mean people walk
more when they already feel better. The wording always says so.
"""

import time
from datetime import date, timedelta

from . import checkins as cq
from . import exercises

HABITS = {
    "sleep": "Slept well",
    "move": "Moved my body",
    "daylight": "Got daylight",
    "connect": "Connected with someone",
    "nature": "Time in nature",
}
MIN_GROUP = 3        # entries needed on each side before comparing
MIN_DIFF = 0.5       # smallest mood difference worth mentioning


def _day(ts: float) -> date:
    return date.fromtimestamp(ts)


def practice_stats(practice: list[dict], today: date | None = None) -> dict:
    """Streaks and skill levels. A streak survives until a whole day is missed."""
    today = today or date.today()
    days = {_day(p["ts"]) for p in practice}
    streak = 0
    d = today if today in days else today - timedelta(days=1)
    while d in days:
        streak += 1
        d -= timedelta(days=1)
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    counts: dict[str, int] = {}
    for p in practice:
        counts[p["exercise"]] = counts.get(p["exercise"], 0) + 1
    return {
        "streak": streak,
        "best": best,
        "total": len(practice),
        "today": today in days,
        "counts": counts,
        "levels": {e["id"]: exercises.level(counts.get(e["id"], 0)) for e in exercises.EXERCISES},
    }


def _avg(xs):
    return sum(xs) / len(xs)


def _compare(with_, without):
    if len(with_) >= MIN_GROUP and len(without) >= MIN_GROUP:
        a, b = _avg(with_), _avg(without)
        if a - b >= MIN_DIFF:
            return a, b
    return None


def build(moods: list[dict], practice: list[dict], history: list[dict]) -> list[dict]:
    out = []

    # mood trend: last 7 check-ins vs the 7 before
    recent, before = moods[:7], moods[7:14]
    if len(recent) >= 3 and len(before) >= 3:
        d = _avg([m["score"] for m in recent]) - _avg([m["score"] for m in before])
        if d >= 0.5:
            out.append({"tone": "good", "text": f"Your mood has averaged {d:.1f} points higher "
                        "in your recent check-ins than the ones before. Something is helping."})
        elif d <= -0.5:
            out.append({"tone": "gentle", "text": f"Your recent check-ins average {-d:.1f} points "
                        "lower than before. Be gentle with yourself, and consider reaching out "
                        "to someone or trying an exercise in Practice."})

    # habits vs mood
    for key, label in HABITS.items():
        tracked = [m for m in moods if m.get("habits") is not None]
        with_ = [m["score"] for m in tracked if key in m["habits"]]
        without = [m["score"] for m in tracked if key not in m["habits"]]
        r = _compare(with_, without)
        if r:
            out.append({"tone": "good", "text": f"On check-ins where you ticked "
                        f"“{label.lower()}”, your mood averaged {r[0]:.1f}, compared "
                        f"with {r[1]:.1f} otherwise."})

    # practice days vs mood
    pdays = {_day(p["ts"]) for p in practice}
    with_ = [m["score"] for m in moods if _day(m["ts"]) in pdays]
    without = [m["score"] for m in moods if _day(m["ts"]) not in pdays]
    r = _compare(with_, without)
    if r:
        out.append({"tone": "good", "text": f"On days you practiced an exercise, your mood "
                    f"averaged {r[0]:.1f}, compared with {r[1]:.1f} on other days."})

    # questionnaire changes
    for kind, q in cq.QUESTIONNAIRES.items():
        mine = [h for h in history if h["kind"] == kind]
        if len(mine) >= 2:
            new, old = mine[0]["total"], mine[1]["total"]
            if new != old:
                better = (new < old) if q["higher_is"] == "worse" else (new > old)
                out.append({"tone": "good" if better else "gentle",
                            "text": f"{q['title']}: {old} → {new} since last time "
                                    f"({'an improvement' if better else 'a bit harder lately'})."})

    stats = practice_stats(practice)
    if stats["streak"] >= 2:
        out.append({"tone": "good", "text": f"You've practiced {stats['streak']} days in a row. "
                    "Each session strengthens those brain pathways."})
    return out


def next_checkin(history: list[dict], kind: str) -> dict:
    """These questionnaires cover two weeks, so suggest one every 14 days."""
    mine = [h for h in history if h["kind"] == kind]
    if not mine:
        return {"last": None, "due": True}
    last = mine[0]
    due_ts = last["ts"] + 14 * 86400
    return {"last": {"ts": last["ts"], "total": last["total"]}, "due": time.time() >= due_ts,
            "due_ts": due_ts}
