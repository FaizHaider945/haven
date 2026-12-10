import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from haven import config, lookup


class FakeClient:
    def __init__(self, reply):
        self.reply, self.last = reply, None

    def chat_stream(self, messages):
        self.last = messages
        yield self.reply


class _FakeWiki(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        _FakeWiki.seen.append(self.path)
        if u.path == "/w/api.php":
            q = parse_qs(u.query)["srsearch"][0]
            hits = [{"title": "Spider-Man"}] if "spider" in q.lower() else []
            body = {"query": {"search": hits}}
        else:
            body = {"title": "Spider-Man", "extract": "Spider-Man is a superhero known for his "
                    "wisecracking humor and sense of responsibility.",
                    "content_urls": {"desktop": {"page": "https://example/wiki/Spider-Man"}}}
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


class TestLocal(unittest.TestCase):
    def test_describe_local(self):
        c = FakeClient('Here is the description: "Funny and brave, cracks jokes."')
        self.assertEqual(lookup.describe_local(c, "  Spider-Man "), "Funny and brave, cracks jokes.")
        self.assertIn('"Spider-Man"', c.last[1]["content"])
        self.assertIn("UNKNOWN", c.last[1]["content"])

    def test_unknown_and_empty(self):
        self.assertEqual(lookup.describe_local(FakeClient("UNKNOWN"), "Zzyzx"), "")
        with self.assertRaises(lookup.LookupError_):
            lookup.describe_local(FakeClient("x"), "   ")

    def test_long_reply_capped_at_sentence(self):
        text = "Kind and calm. " * 60
        out = lookup.tidy(text)
        self.assertLessEqual(len(out), 400)
        self.assertTrue(out.endswith("."))


class TestOnline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), _FakeWiki)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.kw = {"api": f"{base}/w/api.php", "summary": f"{base}/summary/"}

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_search_uses_facts_and_sends_only_the_name(self):
        _FakeWiki.seen.clear()
        c = FakeClient("Witty and caring, always cracking jokes.")
        desc, title = lookup.search_online(c, "Spider-Man", **self.kw)
        self.assertEqual(title, "Spider-Man")
        self.assertEqual(desc, "Witty and caring, always cracking jokes.")
        self.assertIn("wisecracking", c.last[1]["content"])
        self.assertTrue(all("Spider-Man" in p or "Spider" in p for p in _FakeWiki.seen))

    def test_not_found(self):
        self.assertEqual(lookup.search_online(FakeClient("x"), "Qwertyzz", **self.kw), ("", ""))

    def test_offline_gives_friendly_error(self):
        with self.assertRaises(lookup.LookupError_) as cm:
            lookup.wiki_summary("Spider-Man", api="http://127.0.0.1:9/w/api.php",
                                summary="http://127.0.0.1:9/s/")
        self.assertIn("offline", str(cm.exception))

    def test_switch_off(self):
        old = config.ALLOW_ONLINE_LOOKUP
        config.ALLOW_ONLINE_LOOKUP = False
        try:
            with self.assertRaises(lookup.LookupError_):
                lookup.wiki_summary("Spider-Man", **self.kw)
        finally:
            config.ALLOW_ONLINE_LOOKUP = old


if __name__ == "__main__":
    unittest.main()
