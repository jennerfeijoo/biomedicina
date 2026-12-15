from collections import Counter
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import make_server
from local_app.engine import build, catalog, MODELS
from local_app.progress import Progress, stage_count


class MissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.units = catalog()

    def test_all_topics_have_solvable_exercises(self):
        counts = Counter()
        models = set()
        self.assertEqual(len(self.units), 617)
        for key, info in self.units.items():
            for n in range(1, info["count"] + 1):
                deck = build(key, info["path"], info["manual"], n)
                self.assertEqual(len(deck), stage_count(key, n))
                self.assertEqual(deck[-1][0]["kind"], "case")
                for card, answer, feedback in deck:
                    kind = card["kind"]
                    counts[kind] += 1
                    self.assertTrue(feedback)
                    self.assertTrue(card["prompt"])
                    if kind == "model":
                        self.assertTrue(card["low"] <= answer[0] <= card["high"])
                        self.assertNotEqual(card["initial"], answer[0])
                        models.add(f"{key}/{n}")
                        continue
                    options = card["choices"]
                    self.assertEqual(len(set(options)), len(options))
                    self.assertGreaterEqual(len(options), 2)
                    if kind == "case":
                        self.assertTrue(feedback.startswith(options[answer[0]]))
                    else:
                        self.assertEqual(sorted(answer), list(range(len(options))))
                    if kind == "gaps":
                        parts = card["chunks"]
                        rebuilt = parts[0] + "".join(options[i] + parts[k+1] for k, i in enumerate(answer))
                        self.assertEqual(rebuilt, feedback)
                        self.assertEqual(len(answer), 3)
        self.assertEqual(models, set(MODELS))
        self.assertEqual(counts["case"], 2739)
        self.assertEqual(counts["gaps"], counts["case"])

    def test_retry_replay_and_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "state.db"
            p = Progress(db, self.units)
            args = ("algebra/01", 4, 0)
            self.assertNotIn("answer", p.packet(*args))
            self.assertNotIn("clue", p.check(*args, [0]))
            self.assertEqual(p.check(*args, [0])["clue"]["value"], 5)
            self.assertTrue(p.check(*args, [5])["correct"])
            self.assertTrue(p.check(*args, [5])["correct"])
            self.assertFalse(p.check(*args, [2])["correct"])
            reopened = Progress(db, self.units)
            self.assertEqual(reopened.unit("algebra/01")["topics"][3]["passed"], [0])
            self.assertEqual(reopened.summary()["last"], "algebra/01")
            self.assertEqual(sum(u["done"] for u in reopened.summary()["units"]), 1)
            for picks in ([-1], [True], [11], ["5"], [0, 1], None):
                with self.assertRaises(ValueError):
                    p.check(*args, picks)
            with self.assertRaises(ValueError):
                p.check("algebra/01", 1, 0, [0, 0, 0])
            with self.assertRaises(ValueError):
                p.packet("algebra/01", 0, -1)

    def test_local_server(self):
        with tempfile.TemporaryDirectory() as folder:
            server = make_server(0, Path(folder) / "state.db")
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                for path in ("/", "/misiones/", "/ciencias-basicas/algebra/unidades/unidad-01.html"):
                    with urlopen(base + path, timeout=5) as response:
                        self.assertIn(b"/assets/js/missions.js", response.read())
                with urlopen(base + "/api/mapa", timeout=5) as response:
                    self.assertIsNone(json.load(response)["last"])
                payload = json.dumps(dict(key="algebra/01", topic=4, step=0, picks=[5])).encode()
                req = Request(base+"/api/resolver", data=payload, headers={"Content-Type": "application/json"})
                with urlopen(req, timeout=5) as response:
                    self.assertTrue(json.load(response)["correct"])
                req.add_header("Origin", "https://example.org")
                with self.assertRaises(HTTPError) as rejected:
                    urlopen(req, timeout=5)
                self.assertEqual(rejected.exception.code, 403)
                for path in ("/app.py", "/.git/config", "/assets/../README.md", "/data/", "/api/otra"):
                    with self.assertRaises(HTTPError) as denied:
                        urlopen(base+path, timeout=5)
                    self.assertEqual(denied.exception.code, 404)
            finally:
                server.shutdown()
                worker.join()
                server.server_close()
