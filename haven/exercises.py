"""Guided practice exercises (CBT, ACT, DBT, mindfulness, body).

Step types:
  text    - read and continue
  input   - write an answer (NOT saved; checked for crisis words, then forgotten)
  rating  - a 0-10 slider (NOT saved)
  timer   - a countdown in seconds
  breath  - animated cyclic-sighing breathing for a chosen number of minutes
  choose  - pick up to `max` options (NOT saved)
Only the fact that an exercise was completed, and how helpful it felt (1-5), is stored.
"""

LEVELS = [(0, "New"), (1, "Learning"), (3, "Practicing"), (10, "Getting automatic")]


def level(count: int) -> str:
    return [label for cut, label in LEVELS if count >= cut][-1]


def _t(text):
    return {"type": "text", "text": text}


def _in(prompt, placeholder=""):
    return {"type": "input", "text": prompt, "placeholder": placeholder}


def _rate(prompt, low="0 = not at all", high="10 = extremely"):
    return {"type": "rating", "text": prompt, "low": low, "high": high}


def _timer(text, seconds):
    return {"type": "timer", "text": text, "seconds": seconds}


EXERCISES = [
    {
        "id": "breathe", "title": "Breathe with me", "kind": "Breathing", "minutes": 3,
        "why": "Cyclic sighing: two breaths in, one long breath out. The best of four practices "
               "for mood in a 2023 Stanford trial.",
        "note": "Cyclic sighing (5-minute breathwork)",
        "steps": [
            _t("Sit comfortably and drop your shoulders. You'll breathe in through the nose "
               "twice (a full breath, then a small top-up), then breathe out slowly through the "
               "mouth. Follow the circle."),
            {"type": "breath", "text": "Follow the circle", "choices": [1, 3, 5]},
            _t("Notice how your body feels now compared with before. Even a small change counts."),
        ],
    },
    {
        "id": "grounding", "title": "5-4-3-2-1 grounding", "kind": "Grounding", "minutes": 3,
        "why": "Pulls your attention out of a spiral and back into the present through your senses.",
        "note": "5-4-3-2-1 grounding",
        "steps": [
            _t("Take one slow breath. We'll use your senses to come back to right here, right now."),
            _in("Name 5 things you can SEE.", "a lamp, the window, my hands…"),
            _in("Name 4 things you can FEEL.", "my feet on the floor, my sleeves…"),
            _in("Name 3 things you can HEAR.", "traffic, the fan…"),
            _in("Name 2 things you can SMELL (or two smells you like).", ""),
            _in("Name 1 thing you can TASTE, or one kind thing you can say to yourself.", ""),
        ],
    },
    {
        "id": "thought", "title": "Thought record", "kind": "CBT", "minutes": 8,
        "why": "The core CBT skill: catch a thought, test it, and find a fairer one.",
        "note": "CBT thought record",
        "steps": [
            _in("What happened? Just the facts, like a camera would see it.",
                "My friend didn't reply all day."),
            _in("What emotions did you feel?", "hurt, anxious"),
            _rate("How strong was the main emotion?"),
            _in("What went through your mind? (the automatic thought)", "She's angry with me."),
            _in("What supports this thought?", ""),
            _in("What doesn't support it? What would you tell a friend?",
                "She's been busy at work. She was warm last week."),
            _in("What's a fairer, more balanced thought?",
                "I don't know why she hasn't replied. It could be lots of things."),
            _rate("How strong is the emotion now?"),
            _t("Notice any change, even a small one. The goal isn't positive thinking, it's "
               "fair thinking. Each time you do this, questioning thoughts gets easier."),
        ],
    },
    {
        "id": "unhook", "title": "Unhook from a thought", "kind": "ACT", "minutes": 4,
        "why": "From Acceptance and Commitment Therapy: step back from a thought instead of "
               "arguing with it.",
        "note": "",
        "steps": [
            _in("Write down a thought that keeps hooking you.", "I'm not good enough."),
            _rate("How much does it grip you right now?"),
            _t("Now silently say it with this in front: “I'm having the thought that…”"),
            _t("Now one more step back: “I notice I'm having the thought that…”"),
            _t("Thoughts are words and pictures your mind makes. They can come and go without you "
               "obeying them or fighting them, like cars passing outside."),
            _rate("How much does it grip you now?"),
        ],
    },
    {
        "id": "values", "title": "Find your values", "kind": "ACT", "minutes": 5,
        "why": "Values are what matter to you. Small actions linked to them give life meaning, "
               "even on hard days.",
        "note": "",
        "steps": [
            {"type": "choose", "text": "Pick up to 3 values that matter most to you right now.",
             "max": 3, "options": ["Family", "Friendship", "Kindness", "Health", "Learning",
                                   "Creativity", "Faith or spirituality", "Honesty", "Courage",
                                   "Fun", "Nature", "Helping others", "Independence",
                                   "Calm", "Hard work", "Adventure"]},
            _in("Pick one. Why does it matter to you?", ""),
            _in("What's one tiny action today that fits this value?",
                "Text my sister to ask how her exam went."),
            _in("Make it an if-then plan: “If [time or place], then I will [action].”",
                "If I finish lunch, then I'll text my sister."),
        ],
    },
    {
        "id": "tinystep", "title": "Tiny step plan", "kind": "Behavioral activation",
        "minutes": 4,
        "why": "Action comes before motivation. If-then plans had a medium-to-large effect on "
               "reaching goals across 94 studies.",
        "note": "Behavioral activation",
        "steps": [
            _t("When mood is low we wait to feel like doing things. But the brain usually works "
               "the other way: small actions come first, and energy follows."),
            _in("Pick one tiny activity, smaller than feels necessary.",
                "Open the curtains, a 5-minute walk, wash one cup…"),
            _in("Make it an if-then plan: “If [when/where], then I will [activity].”",
                "If I've had breakfast, then I'll walk to the corner and back."),
            _rate("How much do you think you'll enjoy it or feel good after?"),
            _t("After you do it, notice how you actually feel. It's often a bit better than "
               "predicted. That's your brain learning that action helps."),
        ],
    },
    {
        "id": "stop", "title": "STOP skill", "kind": "DBT", "minutes": 2,
        "why": "From DBT: a quick pause to avoid acting on a strong emotion you'd regret.",
        "note": "",
        "steps": [
            _t("S — STOP. Freeze for a moment. Don't react yet."),
            _timer("T — TAKE A STEP BACK. Take a few slow breaths.", 30),
            _in("O — OBSERVE. What's happening around you and inside you?",
                "I'm furious, my jaw is tight, they said something unfair…"),
            _in("P — PROCEED MINDFULLY. What action would you be proud of later?", ""),
        ],
    },
    {
        "id": "opposite", "title": "Opposite action", "kind": "DBT", "minutes": 4,
        "why": "From DBT: when an emotion doesn't fit the facts, acting opposite to its urge can "
               "change the emotion.",
        "note": "",
        "steps": [
            _in("What emotion are you feeling?", "sad, afraid, ashamed, angry…"),
            _in("What is it urging you to do?", "stay in bed, avoid people…"),
            _t("Ask: does this emotion fit the facts, and would acting on the urge help? If not, "
               "try the opposite. Sadness → get active. Fear → gently approach. "
               "Shame → stay connected. Anger → be gentle or step away."),
            _in("What's the opposite action you'll try, all the way (body and voice too)?",
                "Get dressed and sit outside for 10 minutes."),
        ],
    },
    {
        "id": "pmr", "title": "Muscle relaxation", "kind": "Body", "minutes": 4,
        "why": "Progressive muscle relaxation: tensing then releasing teaches your body the "
               "difference between tense and relaxed.",
        "note": "",
        "steps": [
            _t("Tense each area gently (never to the point of pain), hold, then let go and notice "
               "the difference. Skip any area that hurts."),
            _timer("Hands: make fists and squeeze… now release and let them go soft.", 15),
            _timer("Arms: bend your elbows and tense your upper arms… now release.", 15),
            _timer("Shoulders: lift them to your ears… now drop them.", 15),
            _timer("Face: scrunch your face… now let it go smooth.", 15),
            _timer("Stomach: tighten your belly… now release and breathe.", 15),
            _timer("Legs and feet: point your toes and tense your legs… now release.", 15),
            _t("Rest for a moment and notice the feeling of relaxation through your body."),
        ],
    },
    {
        "id": "selfcomp", "title": "Self-compassion break", "kind": "Self-compassion",
        "minutes": 3,
        "why": "Being on your own side makes it easier, not harder, to cope and change.",
        "note": "Self-compassion",
        "steps": [
            _in("What's hard right now?", ""),
            _t("1. Mindfulness: say to yourself, “This is a really hard moment.”"),
            _t("2. Common humanity: “Struggling is part of being human. Other people feel "
               "this too.”"),
            _in("3. Kindness: what would you say to a good friend feeling this? Write it to yourself.",
                "You're doing the best you can with a lot."),
        ],
    },
    {
        "id": "space", "title": "3-minute breathing space", "kind": "Mindfulness", "minutes": 3,
        "why": "A short mindfulness practice from MBCT, which lowers the chance of depression "
               "coming back.",
        "note": "Mindfulness and the 3-minute breathing space",
        "steps": [
            _timer("Minute 1 — Notice: what thoughts, feelings and body sensations are here "
                   "right now? Don't change them, just notice.", 60),
            _timer("Minute 2 — Gather: bring your attention to your breathing, each breath "
                   "in and each breath out.", 60),
            _timer("Minute 3 — Expand: widen your attention to your whole body, your "
                   "posture, your face.", 60),
            _t("Carry this awareness into whatever you do next."),
        ],
    },
    {
        "id": "problem", "title": "Solve a problem", "kind": "Problem solving", "minutes": 6,
        "why": "Breaking a problem into steps turns worry into action.",
        "note": "Scheduled worry time",
        "steps": [
            _in("What's the problem? Describe it simply.", ""),
            _in("Brainstorm: list every possible solution, even silly ones. Don't judge yet.", ""),
            _in("Which one looks most doable? Why?", ""),
            _in("What's the very first small step, and when will you do it?", ""),
        ],
    },
    {
        "id": "ladder", "title": "Fear ladder", "kind": "Exposure", "minutes": 6,
        "why": "Facing fears in small, planned steps teaches the brain's alarm that the "
               "situation is safe.",
        "note": "",
        "steps": [
            _t("This works for everyday fears (speaking up, phone calls, going out). For severe "
               "fears or trauma, please do this with a therapist."),
            _in("What fear do you want to work on?", "Talking in class"),
            _in("List small steps from easiest to hardest (about 5).",
                "1. Ask a classmate a question  2. …  5. Present in class"),
            _in("Which first step will you try this week? Stay until the fear eases a little.", ""),
        ],
    },
    {
        "id": "kindness", "title": "Kindness plan", "kind": "Positive action", "minutes": 3,
        "why": "In a 2023 trial, acts of kindness lifted mood and connection more than a basic "
               "thinking exercise.",
        "note": "Acts of kindness",
        "steps": [
            _in("Plan three small acts of kindness for one day this week.",
                "1. Make tea for mum  2. Compliment a coworker  3. Message an old friend"),
            _in("Which day will you do them?", ""),
            _t("Afterwards, notice how you feel. Try it again on a second day this week."),
        ],
    },
]

BY_ID = {e["id"]: e for e in EXERCISES}
