import re
import unittest

from haven import config
from haven.knowledge import KnowledgeBase


class TestLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(config.KNOWLEDGE_DIR)

    def test_every_note_rates_its_evidence(self):
        self.assertGreaterEqual(len(self.kb.notes), 19)
        for n in self.kb.notes:
            with self.subTest(note=n.title):
                self.assertTrue(n.evidence, "missing evidence line")
                self.assertTrue(n.tags)
                self.assertTrue(n.body)
                self.assertFalse(n.body.lower().startswith(("tags:", "evidence:", "sources:")))

    def test_research_claims_have_sources(self):
        """Any note that quotes study numbers or years must say where they come from."""
        for n in self.kb.notes:
            claims = re.search(r"\b(19|20)\d\d\b|\b\d{2,}(,\d{3})? (people|trials|studies)\b",
                               n.body)
            if claims:
                with self.subTest(note=n.title):
                    self.assertTrue(n.sources, f"quotes research ({claims.group(0)}) without sources")

    def test_context_includes_evidence_for_the_model(self):
        note = self.kb.search("does exercise help depression")[0]
        ctx = note.as_context()
        self.assertIn("Evidence:", ctx)
        self.assertIn("Noetel", ctx)

    def test_new_topics_are_found(self):
        cases = {
            "I feel so lonely, I have no friends": "Loneliness",
            "should I exercise, I feel depressed": "Movement",
            "I'm stuck indoors all day": "nature",
            "I look at my phone in the dark at night": "Light",
            "I want to write about what happened to me": "writing",
            "does food affect mood": "Food",
            "stressed, any breathing trick": "Cyclic sighing",
            "I keep overthinking, racing thoughts": "Mindfulness",
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                titles = [n.title for n in self.kb.search(query)]
                self.assertTrue(any(expected.lower() in t.lower() for t in titles), titles)


if __name__ == "__main__":
    unittest.main()
