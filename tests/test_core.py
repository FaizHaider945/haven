import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from haven import config
from haven.engine import Companion
from haven.knowledge import KnowledgeBase
from haven.llm import OllamaClient, OllamaError
from haven.safety import MEDICATION_FALLBACK, load_helplines
from haven.storage import Vault


class TestVault(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "v.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip_and_encryption_at_rest(self):
        v = Vault(self.path)
        v.create("correct horse battery")
        v.add_message("s1", "user", "my secret worry about exams")
        v.add_mood(3, "rough morning")
        v.close()

        raw = self.path.read_bytes()
        self.assertNotIn(b"secret worry", raw)
        self.assertNotIn(b"rough morning", raw)

        self.assertFalse(Vault(self.path).unlock("wrong passphrase"))
        v2 = Vault(self.path)
        self.assertTrue(v2.unlock("correct horse battery"))
        self.assertEqual(v2.recent_messages("s1", 10)[0]["text"], "my secret worry about exams")
        self.assertEqual(v2.moods()[0]["score"], 3)
        v2.wipe()
        self.assertFalse(self.path.exists())


class TestKnowledge(unittest.TestCase):
    def test_retrieval(self):
        kb = KnowledgeBase(config.KNOWLEDGE_DIR)
        self.assertGreaterEqual(len(kb.notes), 10)
        cases = {
            "I'm having a panic attack, my heart is racing": "panic",
            "I can't sleep, awake every night": "Sleep",
            "I have no motivation and can't get out of bed": "Behavioral",
            "I keep worrying about what if everything goes wrong": "worry",
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                titles = [n.title for n in kb.search(query)]
                self.assertTrue(any(expected.lower() in t.lower() for t in titles), titles)
        self.assertEqual(kb.search("hello"), [])


class FakeClient:
    def __init__(self, chunks):
        self.chunks, self.last_messages = chunks, None

    def chat_stream(self, messages):
        self.last_messages = messages
        if isinstance(self.chunks, Exception):
            raise self.chunks
        yield from self.chunks


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = Vault(Path(self.tmp.name) / "v.db")
        self.vault.create("passphrase123")
        self.kb = KnowledgeBase(config.KNOWLEDGE_DIR)

    def tearDown(self):
        self.vault.close()
        self.tmp.cleanup()

    def make(self, chunks):
        return Companion(FakeClient(chunks), self.vault, self.kb, load_helplines())

    def test_normal_reply_saved(self):
        c = self.make(["That sounds ", "hard."])
        events = list(c.respond("work was stressful"))
        self.assertEqual(events[-1], ("done", "That sounds hard."))
        self.assertEqual([m["role"] for m in self.vault.recent_messages(c.session, 10)],
                         ["user", "assistant"])

    def test_crisis_card_comes_first_and_mode_sticks(self):
        c = self.make(["I'm here with you."])
        events = list(c.respond("I want to end my life"))
        self.assertEqual(events[0][0], "crisis")
        self.assertIn("SAFETY NOTICE", c.client.last_messages[0]["content"])
        list(c.respond("I don't know"))   # follow-up stays in crisis mode
        self.assertIn("SAFETY NOTICE", c.client.last_messages[0]["content"])

    def test_crisis_card_survives_model_failure(self):
        c = self.make(OllamaError("down"))
        kinds = [k for k, _ in c.respond("I want to kill myself")]
        self.assertEqual(kinds, ["crisis", "error"])

    def test_medication_reply_replaced(self):
        c = self.make(["Try taking 20 mg ", "of it."])
        events = list(c.respond("should I take more of my pills?"))
        self.assertIn(("replace", MEDICATION_FALLBACK), events)
        self.assertEqual(self.vault.recent_messages(c.session, 1)[0]["text"], MEDICATION_FALLBACK)

    def test_knowledge_injected(self):
        c = self.make(["ok"])
        list(c.respond("I think I'm having a panic attack"))
        self.assertIn("panic attack", c.client.last_messages[0]["content"].lower())


class _FakeOllama(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"models": [{"name": "llama3.2:3b"}]}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert req["stream"] is True and req["messages"][-1]["role"] == "user"
        self.send_response(200)
        self.end_headers()
        for piece in ("Hello", " there"):
            self.wfile.write((json.dumps({"message": {"content": piece}, "done": False}) + "\n").encode())
        self.wfile.write((json.dumps({"message": {"content": ""}, "done": True}) + "\n").encode())


class TestOllamaClient(unittest.TestCase):
    def test_refuses_remote_hosts(self):
        with self.assertRaises(ValueError):
            OllamaClient("http://example.com:11434", allow_remote=False)
        OllamaClient("http://localhost:11434")   # fine

    def test_streaming_against_fake_server(self):
        server = HTTPServer(("127.0.0.1", 0), _FakeOllama)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            client = OllamaClient(f"http://127.0.0.1:{server.server_port}", "llama3.2:3b")
            self.assertTrue(client.health()[0])
            text = "".join(client.chat_stream([{"role": "user", "content": "hi"}]))
            self.assertEqual(text, "Hello there")
            self.assertFalse(OllamaClient(f"http://127.0.0.1:{server.server_port}", "other").health()[0])
        finally:
            server.shutdown()
            server.server_close()

    def test_unreachable_server(self):
        client = OllamaClient("http://127.0.0.1:9", "llama3.2:3b", timeout=2)
        self.assertFalse(client.health()[0])
        with self.assertRaises(OllamaError):
            list(client.chat_stream([{"role": "user", "content": "hi"}]))


if __name__ == "__main__":
    unittest.main()
