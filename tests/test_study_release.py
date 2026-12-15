"""Regression checks for published course links, objective coverage and worked examples."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class StudyRelease(unittest.TestCase):
    def test_published_entry_points_and_assessments(self):
        manifest = read("data/learning-audit/banks.json")
        summary = read("data/learning-audit/report.json")["summary"]
        self.assertEqual(len(manifest["courses"]), summary["courses"])
        self.assertEqual(summary["blocked_units"], 0)
        self.assertEqual(summary["unit_tests_available"], summary["units"])
        self.assertEqual(summary["final_tests_available"], summary["courses"])
        for course in manifest["courses"]:
            overview = Path(course["path"])
            self.assertTrue(course["final_test_available"], course["id"])
            pages = [overview, overview.parent / "unidades" / "index.html"]
            for unit in course["units"]:
                self.assertTrue(unit["unit_test_available"], unit["source"])
                pages.append(overview.parent / "unidades" / f"unidad-{unit['unit']:02d}.html")
            for path in pages:
                with self.subTest(page=path):
                    html = (ROOT / path).read_text(encoding="utf-8")
                    self.assertEqual(html.count("assets/js/navigation.js"), 1)
                    self.assertEqual(html.count("assets/css/navigation.css"), 1)

    def test_rewritten_material_has_explained_answers_and_transfer(self):
        lessons = 0
        for course in read("data/learning-audit/banks.json")["courses"]:
            for row in course["units"]:
                if not row["reserved_objectives"]:
                    continue
                unit = read(row["source"])
                if unit["assessment_blueprint"]["review_status"] != "draft_pending_external_review":
                    continue
                lessons += 1
                with self.subTest(unit=row["source"]):
                    self.assertEqual(unit["status"], "review")
                    self.assertGreaterEqual(len(unit["worked_examples"]), 4)
                    self.assertGreaterEqual(len(unit["guided_activities"]), 2)
                    questions = unit["self_assessment"]
                    self.assertTrue(all(q["reasoning"].strip() for q in questions))
                    self.assertEqual(len(questions), len({q["question"] for q in questions}))
                    mapped = {k for q in questions for k in q["objective_ids"]}
                    goals = unit["assessment_blueprint"]["objectives"]
                    self.assertEqual(mapped, {g["id"] for g in goals})
                    self.assertEqual(unit["learning_objectives"], [g["description"] for g in goals])
                    for topic in unit["theory_sections"]:
                        paragraphs = topic["paragraphs"]
                        self.assertFalse(any(p in q for i, p in enumerate(paragraphs)
                                             for j, q in enumerate(paragraphs) if i != j))
        self.assertEqual(lessons, 87)

    def test_image_case_calculations(self):
        def lesson(number):
            unit = read(f"data/generated_units/tratamiento-digital-imagenes/unit-{number:02d}.json")
            return " ".join(case["answer"] for case in unit["worked_examples"])

        signal = [3, 5, 9]
        kernel = [-1, 0, 1]
        correlation = sum(x*w for x, w in zip(signal, kernel))
        convolution = sum(x*w for x, w in zip(signal, reversed(kernel)))
        self.assertIn(f"= {correlation} y la convolución", lesson(3))
        self.assertIn(f"= {convolution}.".replace("-", "−"), lesson(3))
        self.assertIn(f"{4/(80*.5):g} ciclos/mm".replace(".", ","), lesson(4))
        square = {(i, j) for i in range(5) for j in range(5)}
        footprint = {(i, j) for i in range(-1, 2) for j in range(-1, 2)}
        dilated = {(x+a, y+b) for x, y in square for a, b in footprint}
        eroded = {(x, y) for x, y in square if all((x+a, y+b) in square for a, b in footprint)}
        self.assertIn(f"= {len(eroded)} puntos", lesson(5))
        self.assertIn(f"= {len(dilated)}.", lesson(5))
        self.assertIn(f"{30/(60+40-30):.3f}".replace(".", ","), lesson(6))

    def test_reading_catalog_references(self):
        catalog = read("data/research_catalog.json")
        courses = {c["id"] for c in read("data/learning-audit/banks.json")["courses"]}
        tracks = {t["id"] for t in read("data/tracks.json")["tracks"]}
        for study in catalog["items"]:
            self.assertTrue(set(catalog["editorial_policy"]["required_fields"]) <= study.keys())
            self.assertTrue(set(study["subject_ids"]) <= courses)
            self.assertTrue(set(study["track_ids"]) <= tracks)
            self.assertTrue(study["source_url"].startswith("https://"))
            self.assertTrue(study["limitations"])
