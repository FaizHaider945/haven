"""Security regression tests. If one of these fails, something unsafe slipped in."""

import base64
import os
import re
import struct
import tempfile
import threading
import unittest
import zlib
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from cryptography.fernet import Fernet

from haven import images, lookup, storage, webapp

HAVEN = Path(webapp.__file__).resolve().parent


def png_bytes(w, h):
    """A valid PNG header claiming w x h pixels (body is tiny)."""
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = zlib.compress(b"\x00" + b"\x00\x00\x00" * min(w, 4))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


class TestEncryption(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "v.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_new_vaults_use_strong_scrypt(self):
        v = storage.Vault(self.path)
        v.create("passphrase123")
        v.close()
        import sqlite3
        conn = sqlite3.connect(self.path)
        try:
            row = conn.execute("SELECT value FROM meta WHERE key='kdf_n'").fetchone()
        finally:
            conn.close()   # Windows can't delete a file that is still open
        self.assertGreaterEqual(int(row[0]), 2 ** 17)

    def test_old_vault_is_upgraded_without_losing_data(self):
        # Build a vault the way Haven 0.1-0.3 did (scrypt 2**15, no kdf_n row).
        with mock.patch.object(storage, "SCRYPT_N", storage._LEGACY_N):
            v = storage.Vault(self.path)
            v.create("old passphrase")
            v.add_message("s", "user", "private words")
            v.add_mood(4, "tired")
            v.save_settings({"wallpaper": "night"})
            v._conn.execute("DELETE FROM meta WHERE key='kdf_n'")
            v._conn.commit()
            v.close()
        before = self.path.read_bytes()
        v = storage.Vault(self.path)
        self.assertTrue(v.unlock("old passphrase"))
        self.assertEqual(v.recent_messages("s", 5)[0]["text"], "private words")
        self.assertEqual(v.moods()[0]["note"], "tired")
        self.assertEqual(v.get_settings()["wallpaper"], "night")
        v.close()
        self.assertNotEqual(before, self.path.read_bytes())
        v = storage.Vault(self.path)
        self.assertFalse(v.unlock("wrong"))
        self.assertTrue(v.unlock("old passphrase"))   # still opens after the upgrade
        v.close()

    def test_guessing_gets_slower(self):
        v = storage.Vault(self.path)
        v.create("passphrase123")
        v.close()
        waits = []
        with mock.patch.object(storage.time, "sleep", waits.append):
            for _ in range(6):
                self.assertFalse(v.unlock("nope"))
            self.assertTrue(v.unlock("passphrase123"))
        self.assertEqual(waits, [2, 4, 8, 16])
        self.assertEqual(v.failures, 0)
        v.close()

    def test_nothing_readable_at_rest(self):
        v = storage.Vault(self.path)
        v.create("passphrase123")
        v.add_message("s", "user", "MY-SECRET-DIARY")
        v.save_settings({"character": {"name": "SECRET-NAME"}, "wallpaper_path": "C:/SECRET-PATH.png"})
        v.close()
        raw = self.path.read_bytes()
        for secret in (b"MY-SECRET-DIARY", b"SECRET-NAME", b"SECRET-PATH"):
            self.assertNotIn(secret, raw)


class TestImages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_fake_picture_rejected(self):
        p = self.dir / "virus.png"
        p.write_bytes(b"MZ\x90\x00 this is really a program")
        self.assertIsNone(images.check(p))
        self.assertIsNone(webapp.image_data_url(p))

    def test_huge_file_rejected(self):
        p = self.dir / "big.png"
        with open(p, "wb") as f:
            f.write(png_bytes(10, 10))
            f.seek(images.MAX_IMAGE_BYTES + 10)
            f.write(b"\x00")
        self.assertIsNone(images.check(p))

    def test_decompression_bomb_rejected(self):
        p = self.dir / "bomb.png"
        p.write_bytes(png_bytes(30000, 30000))     # 900 million pixels from a tiny file
        self.assertEqual(images.check(p), "png")
        with self.assertRaises(Exception):
            images.open_pillow(p)
        self.assertIsNone(webapp.image_data_url(p))

    def test_real_picture_becomes_safe_data_url(self):
        from PIL import Image
        p = self.dir / "ok.jpg"
        Image.new("RGB", (40, 30), (10, 120, 200)).save(p)
        url = webapp.image_data_url(p)
        self.assertRegex(url, r"^data:image/jpeg;base64,[A-Za-z0-9+/=]+$")
        base64.b64decode(url.split(",", 1)[1], validate=True)


class _Big(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"x": "' + b"a" * (lookup.MAX_RESPONSE + 100) + b'"}')


class TestNetwork(unittest.TestCase):
    def test_only_https(self):
        for url in ("http://example.com/x", "file:///etc/passwd", "ftp://x/y"):
            with self.assertRaises(ValueError):
                lookup._get_json(url)

    def test_oversized_response_refused(self):
        srv = HTTPServer(("127.0.0.1", 0), _Big)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(ValueError):
                lookup._get_json(f"http://127.0.0.1:{srv.server_port}/")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_model_must_be_on_this_computer(self):
        from haven.llm import OllamaClient
        for url in ("http://10.0.0.5:11434", "http://evil.example:11434", "http://0.0.0.0:11434"):
            with self.assertRaises(ValueError):
                OllamaClient(url, allow_remote=False)


class TestWebPage(unittest.TestCase):
    def test_page_blocks_network_and_eval(self):
        html = webapp.build_html()
        csp = re.search(r'Content-Security-Policy" content="([^"]+)"', html).group(1)
        for rule in ("default-src 'none'", "connect-src 'none'", "img-src data:", "form-action 'none'"):
            self.assertIn(rule, csp)
        self.assertNotIn("unsafe-eval", csp)
        self.assertNotRegex(html, r'(src|href)=["\']https?://')

    def test_no_unsafe_html_insertion(self):
        js = (HAVEN / "web" / "app.js").read_text(encoding="utf-8")
        uses = [line.strip() for line in js.splitlines() if re.search(r"\.innerHTML\s*\+?=", line)]
        self.assertEqual(uses, ["t.innerHTML = ICONS[name];   // constant strings only"])
        for bad in ("eval(", "new Function", "document.write", "insertAdjacentHTML", "outerHTML ="):
            self.assertNotIn(bad, js)


class TestApiInputs(unittest.TestCase):
    """The page is treated as untrusted: every API input is checked."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()

        class Client:
            model = "test"

            def health(self):
                return True, "ok"

            def chat_stream(self, messages):
                yield "ok"

        cls.api = webapp.Api(client=Client(), vault_path=Path(cls.tmp.name) / "v.db")
        assert cls.api.create("passphrase123", "18+")["ok"]

    @classmethod
    def tearDownClass(cls):
        cls.api._vault.close()
        cls.tmp.cleanup()

    def test_exposed_methods_are_exactly_these(self):
        public = sorted(n for n in dir(self.api) if not n.startswith("_") and callable(getattr(self.api, n)))
        self.assertEqual(public, sorted([
            "add_mood", "boot", "brain", "checkin_history", "choose_wallpaper",
            "complete_exercise", "create", "delete_all", "describe_local", "exercises",
            "get_safety_plan", "hush", "insights", "library", "library_search", "listen", "lock", "moods",
            "natural_voice", "new_conversation", "poll", "practice_stats", "questionnaires", "quit",
            "safety_check", "save_safety_plan", "say", "search_online", "send", "set_age",
            "set_character", "set_theme", "set_voice", "set_wallpaper", "setup", "state", "submit_checkin", "unlock"]))

    def test_bad_inputs_rejected(self):
        a = self.api
        self.assertIn("error", a.add_mood("5"))
        self.assertIn("error", a.add_mood(True))
        self.assertIn("error", a.add_mood(11))
        self.assertIn("error", a.set_theme("custom", "red;} body{display:none"))
        self.assertIn("error", a.set_theme("../../etc"))
        self.assertIn("error", a.set_wallpaper("../../secret"))
        self.assertIn("error", a.set_character("hero"))
        self.assertIn("error", a.set_character({"id": "custom", "name": 5, "style": []}))
        self.assertIn("error", a.set_character({"id": "nope"}))
        self.assertIn("error", a.send({"text": "x"}))
        self.assertIn("error", a.create("short", "18+"))
        self.assertIn("error", a.create("long enough passphrase", "99"))
        self.assertIn("error", a.save_safety_plan({"reasons": "not a list"}))
        self.assertIn("error", a.save_safety_plan({"hack": ["x"]}))
        self.assertIn("error", a.save_safety_plan([1, 2]))
        self.assertFalse(a.set_age("13-17")["ok"])   # can't change once set
        self.assertEqual(a.library_search(None), [])
        self.assertIn("error", a.setup("rm -rf"))
        self.assertIn("error", a.setup({"action": "pull"}))

    def test_long_inputs_are_capped(self):
        a = self.api
        r = a.set_character({"id": "custom", "name": "N" * 500, "style": "S" * 5000,
                             "color": "javascript:alert(1)", "symbol": "<script>"})
        c = r["character"]
        self.assertLessEqual(len(c["name"]), 30)
        self.assertLessEqual(len(c["style"]), 400)
        self.assertTrue(c["color"].startswith("#"))
        self.assertNotIn("<", c["symbol"])
        self.assertTrue(a.add_mood(5, "x" * 50000)["ok"])
        self.assertLessEqual(len(a.moods()[0]["note"]), webapp.MAX_NOTE)


if __name__ == "__main__":
    unittest.main()
