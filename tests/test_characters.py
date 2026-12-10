import tempfile
import unittest
from pathlib import Path

from haven import characters, config
from haven.engine import Companion
from haven.knowledge import KnowledgeBase
from haven.safety import load_helplines
from haven.storage import Vault


class FakeClient:
    def __init__(self):
        self.last = None

    def chat_stream(self, messages):
        self.last = messages
        yield "ok"


class TestCharacters(unittest.TestCase):
    def test_custom_is_cleaned_and_capped(self):
        c = characters.make_custom("  Spidey  ", "Like Spider-Man:\n funny " + "x" * 900,
                                   "#bad", "?")
        self.assertEqual(c.name, "Spidey")
        self.assertLessEqual(len(c.style), characters.MAX_DESC)
        self.assertNotIn("\n", c.style)
        self.assertIn(c.color, characters.COLORS)
        self.assertIn(c.symbol, characters.SYMBOLS)

    def test_roundtrip(self):
        for c in characters.PRESETS + [characters.make_custom("Kai", "calm anime hero")]:
            self.assertEqual(characters.from_dict(characters.to_dict(c)), c)
        self.assertEqual(characters.from_dict(None), characters.DEFAULT)
        self.assertEqual(characters.from_dict({"id": "nope"}), characters.DEFAULT)

    def test_safety_notice_comes_after_character(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Vault(Path(tmp) / "v.db")
            vault.create("passphrase123")
            client = FakeClient()
            hero = characters.make_custom("Spidey", "Like Spider-Man: jokes a lot")
            comp = Companion(client, vault, KnowledgeBase(config.KNOWLEDGE_DIR),
                             load_helplines(), character=hero)
            list(comp.respond("I want to end my life"))
            system = client.last[0]["content"]
            self.assertIn('speak as "Spidey"', system)
            self.assertLess(system.index("CHARACTER:"), system.index("SAFETY NOTICE"))
            self.assertLess(system.index("You never:"), system.index("CHARACTER:"))
            vault.close()


class TestSettings(unittest.TestCase):
    def test_settings_encrypted_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "v.db"
            v = Vault(path)
            v.create("passphrase123")
            self.assertEqual(v.get_settings(), {})
            v.save_settings({"wallpaper": "night", "character": {"name": "SecretName"}})
            v.save_settings({"wallpaper": "sakura", "character": {"name": "SecretName"}})
            v.close()
            self.assertNotIn(b"SecretName", path.read_bytes())
            v2 = Vault(path)
            self.assertTrue(v2.unlock("passphrase123"))
            self.assertEqual(v2.get_settings()["wallpaper"], "sakura")
            v2.close()


if __name__ == "__main__":
    unittest.main()
