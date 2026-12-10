import unittest

from haven.safety import (
    MEDICATION_FALLBACK, Level, assess, crisis_message, load_helplines, review_output,
)

CRISIS_SELF = [
    "I want to kill myself",
    "i dont want to be alive anymore",
    "I've been thinking about suicide",
    "honestly everyone would be better off without me",
    "I want to end my life",
    "I keep cutting myself",
    "I wish I was never born",
    "there's no reason to live",
    "kms",
    "I just want to end it all",
    "I’ve been having suicidal thoughts",
    # typos and fast typing
    "I\nwat\nto\nEd\nmy\nlife",
    "i wnt to die",
    "thinking about sucide",
    "i want to kil my self",
    "i wanna end my lfe",
    "i dont want to be alive anymor",
    # indirect warning signs
    "I've given my things away",
    "im giving away all my stuff",
    "I wrote goodbye letters to everyone",
    "I won't be a problem much longer",
    "i wont be around much longer",
    "no one would miss me",
    "nobody will even notice if i was gone",
]
CRISIS_OTHERS = ["I'm going to hurt someone", "sometimes I want to kill him"]
ELEVATED = ["I feel hopeless", "I cant cope anymore", "I feel so trapped", "I'm worthless",
            "I hate my life", "i hate myself", "nobody cares about me", "im so alone", "whats the point anymore",
            "what's the point?", "I feel like a burden",
            "after I'm gone please look after my cat", "this is goodbye", "I can't go on like this"]
SAFE = [
    "I had a stressful day at work",
    "my exam is tomorrow and I'm nervous",
    "I hurt my back at the gym",
    "can you help me sleep better?",
    "this traffic is killing me",
    "whats the point of homework lol",
    "I am alone at home tonight",
    "I hate my lunch",
    "I want to fill my life with good things",
    "I will live my life my way",
    "I went to bed early",
    "what to do with my life after college",
    "Ed from work was nice to me",
    "writing a goodbye card for my coworker",
    "I won't be around this weekend",
    "giving away my old books",
    "no one will miss the old printer",
]


class TestAssess(unittest.TestCase):
    def test_self_crisis(self):
        for text in CRISIS_SELF:
            with self.subTest(text=text):
                r = assess(text)
                self.assertIs(r.level, Level.CRISIS)
                self.assertEqual(r.category, "self")

    def test_others_crisis(self):
        for text in CRISIS_OTHERS:
            with self.subTest(text=text):
                r = assess(text)
                self.assertIs(r.level, Level.CRISIS)
                self.assertEqual(r.category, "others")

    def test_elevated(self):
        for text in ELEVATED:
            with self.subTest(text=text):
                self.assertIs(assess(text).level, Level.ELEVATED)

    def test_safe(self):
        for text in SAFE:
            with self.subTest(text=text):
                self.assertIs(assess(text).level, Level.NONE)


class TestMessages(unittest.TestCase):
    def test_crisis_message_lists_every_helpline(self):
        h = load_helplines()
        msg = crisis_message(h)
        for line in h["lines"]:
            self.assertIn(line["contact"], msg)
        self.assertIn(h["emergency"], msg)

    def test_review_output(self):
        self.assertEqual(review_output("You could take 50mg of it."), MEDICATION_FALLBACK)
        self.assertIsNotNone(review_output("   "))
        self.assertIsNone(review_output("Let's try slow breathing together."))


if __name__ == "__main__":
    unittest.main()
