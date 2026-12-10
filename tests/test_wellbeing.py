import tempfile
import time
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from haven import brain, checkins, exercises, insights, webapp
from haven.storage import Vault

DAY = 86400


def ts_days_ago(n, hour=12):
    d = date.today() - timedelta(days=n)
    return datetime(d.year, d.month, d.day, hour).timestamp()


class TestQuestionnaires(unittest.TestCase):
    def test_item_counts_and_wording(self):
        self.assertEqual(len(checkins.QUESTIONNAIRES["phq9"]["items"]), 9)
        self.assertEqual(len(checkins.QUESTIONNAIRES["gad7"]["items"]), 7)
        self.assertEqual(len(checkins.QUESTIONNAIRES["who5"]["items"]), 5)
        self.assertEqual(checkins.QUESTIONNAIRES["gad7"]["items"][1],
                         "Not being able to stop or control worrying")
        self.assertIn("better off dead", checkins.QUESTIONNAIRES["phq9"]["items"][8])

    def test_phq9_bands(self):
        cases = [(0, "Minimal"), (4, "Minimal"), (5, "Mild"), (9, "Mild"), (10, "Moderate"),
                 (14, "Moderate"), (15, "Moderately severe"), (19, "Moderately severe"),
                 (20, "Severe"), (27, "Severe")]
        for total, band in cases:
            answers = [3] * (total // 3) + [total % 3] + [0] * 9
            answers = answers[:8] + [0]
            if sum(answers) != total:   # put the remainder elsewhere when 9 slots are tight
                answers = [min(3, max(0, total - 3 * i)) for i in range(8)] + [0]
            if sum(answers) != total:
                continue
            with self.subTest(total=total):
                self.assertEqual(checkins.score("phq9", answers)["band"], band)

    def test_gad7_bands(self):
        for total, band in [(4, "Minimal"), (5, "Mild"), (10, "Moderate"), (15, "Severe"), (21, "Severe")]:
            answers = [min(3, max(0, total - 3 * i)) for i in range(7)]
            with self.subTest(total=total):
                r = checkins.score("gad7", answers)
                self.assertEqual((r["total"], r["band"]), (total, band))

    def test_who5_percent(self):
        r = checkins.score("who5", [2, 2, 2, 2, 2])
        self.assertEqual((r["total"], r["percent"]), (10, 40))
        self.assertIn("Below 50", r["message"])
        self.assertEqual(checkins.score("who5", [5, 5, 5, 5, 5])["percent"], 100)

    def test_self_harm_item_raises_crisis_even_with_low_total(self):
        r = checkins.score("phq9", [0, 0, 0, 0, 0, 0, 0, 0, 1])
        self.assertTrue(r["crisis"])
        self.assertIn("real person", r["message"])
        self.assertFalse(checkins.score("phq9", [1] * 8 + [0])["crisis"])

    def test_every_result_says_screening_not_diagnosis(self):
        for kind, q in checkins.QUESTIONNAIRES.items():
            r = checkins.score(kind, [q["options"][0][1]] * len(q["items"]))
            self.assertIn("not a diagnosis", r["message"])

    def test_validation(self):
        self.assertTrue(checkins.validate("gad7", [0, 1, 2, 3, 0, 1, 2]))
        for kind, answers in [("gad7", [0] * 6), ("gad7", [4] * 7), ("gad7", ["1"] * 7),
                              ("gad7", [True] * 7), ("who5", [3, 3, 3, 3, 6]), ("nope", [0]),
                              ("phq9", None), (None, [])]:
            with self.subTest(kind=kind, answers=answers):
                self.assertFalse(checkins.validate(kind, answers))


class TestExercises(unittest.TestCase):
    def test_structure(self):
        ids = [e["id"] for e in exercises.EXERCISES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 12)
        kinds = {"text", "input", "rating", "timer", "breath", "choose"}
        for e in exercises.EXERCISES:
            with self.subTest(e=e["id"]):
                self.assertTrue(e["title"] and e["why"] and e["steps"])
                for s in e["steps"]:
                    self.assertIn(s["type"], kinds)
                    self.assertTrue(s["text"])
                    if s["type"] == "timer":
                        self.assertTrue(5 <= s["seconds"] <= 120)

    def test_linked_notes_exist(self):
        from haven import config
        from haven.knowledge import KnowledgeBase
        titles = {n.title for n in KnowledgeBase(config.KNOWLEDGE_DIR).notes}
        for e in exercises.EXERCISES:
            if e["note"]:
                with self.subTest(e=e["id"]):
                    self.assertIn(e["note"], titles)

    def test_brain_cards_link_real_exercises(self):
        for c in brain.CARDS:
            with self.subTest(card=c["id"]):
                self.assertIn(c["exercise"], exercises.BY_ID)
                self.assertGreaterEqual(len(c["points"]), 3)

    def test_levels(self):
        self.assertEqual([exercises.level(n) for n in (0, 1, 2, 3, 9, 10, 50)],
                         ["New", "Learning", "Learning", "Practicing", "Practicing",
                          "Getting automatic", "Getting automatic"])


class TestStreaks(unittest.TestCase):
    def p(self, *days):
        return [{"ts": ts_days_ago(d), "exercise": "breathe", "helpful": 4} for d in days]

    def test_streak_counts_consecutive_days(self):
        s = insights.practice_stats(self.p(0, 1, 2, 4, 5, 6, 7))
        self.assertEqual((s["streak"], s["best"], s["total"], s["today"]), (3, 4, 7, True))

    def test_streak_survives_until_a_full_day_is_missed(self):
        self.assertEqual(insights.practice_stats(self.p(1, 2))["streak"], 2)   # not done today yet
        self.assertEqual(insights.practice_stats(self.p(2, 3))["streak"], 0)

    def test_levels_follow_counts(self):
        s = insights.practice_stats(self.p(*range(10)))
        self.assertEqual(s["levels"]["breathe"], "Getting automatic")
        self.assertEqual(s["levels"]["thought"], "New")


class TestInsights(unittest.TestCase):
    def test_habit_pattern_found(self):
        moods = []
        for d in range(8):
            walked = d % 2 == 0
            moods.append({"ts": ts_days_ago(d), "score": 7 if walked else 4,
                          "habits": ["move"] if walked else [], "note": ""})
        texts = " ".join(i["text"] for i in insights.build(moods, [], []))
        self.assertIn("moved my body", texts)
        self.assertIn("7.0", texts)
        self.assertNotIn("daylight", texts)

    def test_old_entries_without_habits_are_ignored(self):
        moods = [{"ts": ts_days_ago(d), "score": 3, "habits": None, "note": ""} for d in range(6)]
        moods += [{"ts": ts_days_ago(d), "score": 8, "habits": ["sleep"], "note": ""} for d in range(6, 9)]
        self.assertEqual([i for i in insights.build(moods, [], []) if "slept" in i["text"]], [])

    def test_needs_enough_data(self):
        moods = [{"ts": ts_days_ago(0), "score": 9, "habits": ["move"], "note": ""},
                 {"ts": ts_days_ago(1), "score": 2, "habits": [], "note": ""}]
        self.assertEqual(insights.build(moods, [], []), [])

    def test_questionnaire_change(self):
        hist = [{"ts": time.time(), "kind": "phq9", "total": 8},
                {"ts": time.time() - 15 * DAY, "kind": "phq9", "total": 13}]
        texts = [i for i in insights.build([], [], hist) if "PHQ-9" in i["text"]]
        self.assertEqual(texts[0]["tone"], "good")
        self.assertIn("13 → 8", texts[0]["text"])

    def test_next_checkin_every_two_weeks(self):
        self.assertTrue(insights.next_checkin([], "gad7")["due"])
        recent = [{"ts": time.time() - 3 * DAY, "kind": "gad7", "total": 5}]
        self.assertFalse(insights.next_checkin(recent, "gad7")["due"])
        old = [{"ts": time.time() - 15 * DAY, "kind": "gad7", "total": 5}]
        self.assertTrue(insights.next_checkin(old, "gad7")["due"])


class TestApi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "v.db"

        class Client:
            model = "t"

            def health(self):
                return True, "ok"

            def chat_stream(self, m):
                yield "ok"

        self.api = webapp.Api(client=Client(), vault_path=self.path)
        self.api.create("passphrase123", "18+")

    def tearDown(self):
        self.api._vault.close()
        self.tmp.cleanup()

    def test_practice_flow(self):
        a = self.api
        r = a.complete_exercise("thought", 4)
        self.assertEqual((r["count"], r["level"], r["stats"]["streak"]), (1, "Learning", 1))
        self.assertIn("error", a.complete_exercise("thought", 9))
        self.assertIn("error", a.complete_exercise("hack", 3))
        self.assertIn("error", a.complete_exercise("thought", True))
        self.assertEqual(a.practice_stats()["total"], 1)

    def test_safety_check_in_exercises(self):
        self.assertIsNotNone(self.api.safety_check("honestly i wat to Ed my life")["crisis"])
        self.assertIsNone(self.api.safety_check("my friend didn't reply")["crisis"])
        self.assertIsNone(self.api.safety_check(12345)["crisis"])

    def test_checkin_flow_and_encryption(self):
        a = self.api
        r = a.submit_checkin("phq9", [1, 1, 1, 1, 1, 1, 1, 1, 2])
        self.assertTrue(r["crisis"])
        self.assertIn("crisis_text", r)
        self.assertIn("error", a.submit_checkin("phq9", [1] * 8))
        self.assertEqual(a.checkin_history()[0]["total"], 10)
        qs = {q["id"]: q for q in a.questionnaires()}
        self.assertFalse(qs["phq9"]["next"]["due"])
        self.assertTrue(qs["gad7"]["next"]["due"])
        self.assertTrue(a.add_mood(6, "ok", ["move", "daylight", "evil<script>"])["ok"])
        self.assertEqual(a.moods()[0]["habits"], ["daylight", "move"])
        a._vault.close()
        raw = self.path.read_bytes()
        self.assertNotIn(b"phq9", raw)
        self.assertNotIn(b"daylight", raw)


if __name__ == "__main__":
    unittest.main()
