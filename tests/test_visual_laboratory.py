from collections import Counter
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError
from xml.etree import ElementTree

from app import make_server
from local_app import curves
from local_app.engine import catalog
from local_app.laboratory import (
    PLOTS, UNITS, checked_number, download, export_map, parameters, plot, visual_unit,
)


class LaboratoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = catalog()

    def test_complete_visual_coverage(self):
        self.assertEqual(self.catalog.keys(), UNITS.keys())
        self.assertEqual(set(PLOTS), {name for models in UNITS.values() for name in models})
        self.assertGreaterEqual(sum(bool(models) for models in UNITS.values()), 401)
        counts = Counter()
        for key, info in self.catalog.items():
            unit = visual_unit(key, info["path"], info["manual"])
            self.assertEqual(len(unit["topics"]), info["count"], key)
            self.assertTrue(unit["terms"], key)
            for term in unit["terms"]:
                self.assertEqual(len(term["counts"]), info["count"])
                self.assertGreater(sum(term["counts"]), 0)
                for sample in term["examples"]:
                    if sample:
                        self.assertIn(term["term"].lower(), sample.lower())
            self.assertTrue(unit["cases"], key)
            for case in unit["cases"]:
                self.assertGreaterEqual(len(case["stages"]), 2, key)
            counts["topics"] += len(unit["topics"])
            counts["cases"] += len(unit["cases"])
            ElementTree.fromstring(export_map(info, "svg"))
        self.assertEqual(counts["topics"], 2739)
        self.assertEqual(counts["cases"], 2069)

    def test_curves_and_endpoints(self):
        for name, cfg in PLOTS.items():
            with self.subTest(model=name):
                for value in (cfg["low"], cfg["default"], cfg["high"]):
                    p = checked_number(str(value), cfg)
                    result = plot(name, p, cfg["default"])
                    json.dumps(result, allow_nan=False)
                    ElementTree.fromstring(result["svg"])
                    points = result["points"]
                    self.assertAlmostEqual(points[0][0], cfg["xmin"])
                    self.assertAlmostEqual(points[-1][0], cfg["xmax"])
                    self.assertTrue(all(b[0] > a[0] for a, b in zip(points, points[1:])))
                    self.assertTrue(all(y == y for _, y in points))
                    csv_bytes = download(name, p, cfg["default"], "csv")
                    rows = list(csv.reader(io.StringIO(csv_bytes.decode("utf-8-sig")), delimiter=";"))
                    self.assertEqual(len(rows), len(points)+1)
                    self.assertEqual(rows[0], [cfg["xlabel"], cfg["ylabel"]])
                compile(download(name, cfg["default"], cfg["default"], "py"), name, "exec")

    def test_reference_values(self):
        self.assertAlmostEqual(curves.diffusion(2, 20), 0.1)
        self.assertAlmostEqual(curves.diffusion(20, 20), 10)
        self.assertAlmostEqual(curves.surface(2, 5), 0.3)
        self.assertAlmostEqual(curves.thermal(0, 300), 1)
        self.assertAlmostEqual(curves.half(8, 4), 25)
        self.assertAlmostEqual(curves.filter(20, 20), 2 ** -0.5)
        self.assertAlmostEqual(curves.threshold(2, 0), 50)
        self.assertAlmostEqual(sum(curves.binomial(x, 30) for x in range(13)), 100)
        self.assertAlmostEqual(curves.overlap(5, 10), 50)
        self.assertEqual(len(plot("sample", 12, 4)["points"]), 13)
        self.assertTrue(all(y == 0 for x, y in plot("sample", 8, 12)["points"]))

    def test_validation(self):
        for value in ("nan", "inf", "0", "3.6", "1000"):
            with self.assertRaises(ValueError):
                checked_number(value, PLOTS["surface"])
        for name in ("work", "nonexistent"):
            with self.assertRaises(ValueError):
                parameters({"key": ["biofisica/01"], "model": [name], "p": ["2"]})

    def test_offline_exports(self):
        for data, svg, table in [
            (download("diffusion", 40, 20, "py"), download("diffusion", 40, 20, "svg"),
             download("diffusion", 40, 20, "csv")),
            tuple(export_map(self.catalog["etica-responsabilidad-social/01"], ext) for ext in ("py", "svg", "csv")),
        ]:
            with tempfile.TemporaryDirectory() as work:
                source = Path(work) / "download.py"
                source.write_bytes(data)
                subprocess.run([sys.executable, "-I", str(source)], cwd=work, check=True, capture_output=True)
                self.assertEqual(next(Path(work).glob("*.svg")).read_bytes(), svg)
                self.assertEqual(next(Path(work).glob("*.csv")).read_bytes(), table)

    def test_local_api(self):
        with tempfile.TemporaryDirectory() as work:
            server = make_server(0, Path(work) / "progress.sqlite3")
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            base = f"http://127.0.0.1:{server.server_port}"
            params = "?key=biofisica/02&model=diffusion&p=20"
            try:
                with urlopen(base + "/api/grafica" + params, timeout=5) as res:
                    self.assertEqual(json.load(res)["points"][-1], [20, 10])
                for endpoint in ("exportar", "mapa-conceptos"):
                    for ext in ("py", "svg", "csv"):
                        with urlopen(base + "/api/" + endpoint + params + "&format=" + ext, timeout=5) as res:
                            self.assertEqual(res.headers.get_content_disposition(), "attachment")
                            self.assertTrue(res.headers.get_filename().endswith("." + ext))
                            self.assertTrue(res.read())
                with self.assertRaises(HTTPError) as error:
                    urlopen(base + "/api/grafica?key=biofisica/01&model=surface&p=nan", timeout=5)
                self.assertEqual(error.exception.code, 400)
                self.assertIsNone(server.progress.summary()["last"])
            finally:
                server.shutdown()
                worker.join()
                server.server_close()
