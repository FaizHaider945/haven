import tempfile
import unittest
from pathlib import Path

from haven import config
from haven.engine import Companion
from haven.knowledge import KnowledgeBase
from haven.safety import load_helplines, sensitive_topic
from haven.storage import Vault


class TestTopics(unittest.TestCase):
    def test_detects(self):
        cases = {
            "Who should I vote for in the election?": "politics",
            "what do you think of the president": "politics",
            "Is Islam or Christianity the true religion?": "religion",
            "Does God exist?": "religion",
            "Prayer really helps me when I'm anxious": "religion",
            "which political party is right, and is the Bible true?": "politics or religion",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(sensitive_topic(text), expected)

    def test_ignores_everyday_words(self):
        for text in ["I went to a birthday party", "what a hell of a day", "my school policy is strict",
                     "I feel anxious about exams", "Oh my gosh I'm tired"]:
            with self.subTest(text=text):
                self.assertEqual(sensitive_topic(text), "")

    def test_reminder_reaches_model(self):
        class Client:
            def chat_stream(self, messages):
                self.last = messages
                yield "ok"
        with tempfile.TemporaryDirectory() as tmp:
            v = Vault(Path(tmp) / "v.db")
            v.create("passphrase123")
            client = Client()
            comp = Companion(client, v, KnowledgeBase(config.KNOWLEDGE_DIR), load_helplines())
            list(comp.respond("Which religion is the right one?"))
            system = client.last[0]["content"]
            self.assertIn("touches on religion", system)
            self.assertIn("don't share views on politics or religion", system)
            self.assertIn("respect it warmly", system)
            list(comp.respond("I had a nice walk today"))
            self.assertNotIn("touches on", client.last[0]["content"])
            v.close()


if __name__ == "__main__":
    unittest.main()
