"""'Your brain explained' cards. Plain-language neuroscience, each linked to a practice.
Diagrams are drawn in the page (web/app.js, DIAGRAMS) from the card id."""

CARDS = [
    {
        "id": "plasticity", "title": "Your brain changes with practice",
        "lead": "Neuroplasticity: every time you practice, the brain connections you use get stronger.",
        "points": [
            "Brain cells that are used together build stronger links. Repeating a skill makes its "
            "pathway faster and easier, like a footpath that becomes a road.",
            "This works at any age. Skills like calming down or questioning a harsh thought can "
            "be learned like any other skill.",
            "Habits take time: in a UCL study, a new daily habit took 66 days on average to "
            "become automatic, with a wide range between people.",
            "Missing one day didn't spoil habit-building in that study. Consistency matters more "
            "than perfection.",
        ],
        "source": "Lally et al., European Journal of Social Psychology, 2009 (UCL habit study)",
        "exercise": "tinystep",
    },
    {
        "id": "stress", "title": "The stress response",
        "lead": "Stress is your body getting ready for action. It's useful in short bursts, "
                "and draining when it never switches off.",
        "points": [
            "When the brain senses a threat, it signals the body to release adrenaline within "
            "seconds (racing heart, fast breathing) and the stress hormone cortisol more slowly.",
            "This is great for a real emergency, but worries, deadlines and arguments can keep "
            "it switched on for hours or days.",
            "You can help switch it off from the body side: a long, slow out-breath and physical "
            "movement both signal to the brain that the danger has passed.",
        ],
        "source": "",
        "exercise": "breathe",
    },
    {
        "id": "alarm", "title": "Panic: the brain's smoke alarm",
        "lead": "The amygdala works like a smoke alarm: fast, protective, and sometimes too sensitive.",
        "points": [
            "The amygdala reacts to possible danger before the thinking part of the brain has "
            "checked the facts. That's why fear can arrive before you know why.",
            "A false alarm feels exactly like a real one: racing heart, dizziness, feeling unreal. "
            "It's frightening, but in a healthy body the alarm itself isn't dangerous.",
            "Grounding through the senses and slow breathing help the thinking brain catch up and "
            "tell the alarm it can turn off.",
        ],
        "source": "",
        "exercise": "grounding",
    },
    {
        "id": "naming", "title": "Name it to tame it",
        "lead": "Putting feelings into words can calm the brain's emotional alarm.",
        "points": [
            "In brain-scan studies, simply labeling an emotion (“this is anger”) was linked "
            "to lower activity in the amygdala and more activity in a calming part of the "
            "prefrontal cortex.",
            "That's one reason journaling, talking to someone, and thought records can help: they "
            "turn a storm of feeling into words you can look at.",
            "Thoughts aren't facts. Noticing “I'm having the thought that…” gives you "
            "space to choose what to do.",
        ],
        "source": "Lieberman et al., Psychological Science, 2007",
        "exercise": "unhook",
    },
    {
        "id": "motivation", "title": "Motivation: action comes first",
        "lead": "Waiting to “feel like it” often doesn't work when mood is low.",
        "points": [
            "The brain's reward system (which uses the chemical dopamine) helps us learn what's "
            "worth doing by noticing when things turn out well.",
            "When mood is low, this system can feel switched off, so nothing seems worth the "
            "effort and we do less, which makes mood lower still.",
            "Small actions give the reward system something to learn from. That's why behavioral "
            "activation (tiny planned steps) works as well as CBT in a large trial.",
        ],
        "source": "Richards et al., The Lancet, 2016 (COBRA trial)",
        "exercise": "tinystep",
    },
    {
        "id": "habits", "title": "The habit loop",
        "lead": "Habits run on a loop: cue → action → reward. Change the loop, change the habit.",
        "points": [
            "A cue (a time, place or feeling) triggers an action, and a reward makes the brain "
            "more likely to repeat it next time.",
            "If-then plans link a new action to a clear cue: “If I finish dinner, then I walk "
            "for 10 minutes.” Across 94 studies they had a medium-to-large effect on reaching goals.",
            "Make the new habit tiny and easy at first. Ease beats willpower.",
        ],
        "source": "Gollwitzer & Sheeran, Advances in Experimental Social Psychology, 2006 "
                  "(meta-analysis of 94 studies)",
        "exercise": "values",
    },
    {
        "id": "sleep", "title": "Sleep: the brain's night shift",
        "lead": "Sleep isn't the brain switching off. It's busy maintenance.",
        "points": [
            "During sleep the brain strengthens and sorts the day's memories, including new skills "
            "you've practiced.",
            "Studies in mice found the brain clears away waste faster during sleep. Scientists "
            "are still studying how this works in people.",
            "Sleep loss makes the emotional alarm more reactive, which is why everything feels "
            "harder when you're tired. Improving sleep improved mental health across 65 trials.",
        ],
        "source": "Xie et al., Science, 2013 (mice); Scott et al., Sleep Medicine Reviews, 2021",
        "exercise": "space",
    },
]

BY_ID = {c["id"]: c for c in CARDS}
