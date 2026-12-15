"""Regression coverage for the two lesson layouts and study decks."""
from html import unescape
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from advanced_unit_renderer import render_self_assessment, render_theory_text, render_worked_examples
from study_prompts import opener, prompts, with_counterexample


class StudyTests(unittest.TestCase):
    def test_openers_and_decks_on_all_public_lessons(self):
        pages = list(ROOT.glob("*/*/unidades/unidad-*.html"))
        subjects = {path.parents[1].name for path in pages}
        self.assertEqual(subjects, set(prompts()))
        self.assertEqual(len(subjects), len({item["question"] for item in prompts().values()}))
        self.assertGreaterEqual(len(pages), 617)
        for page in pages:
            with self.subTest(page=page.relative_to(ROOT)):
                source = page.read_text(encoding="utf-8")
                for token in ("assets/js/study.js", "assets/css/study.css", 'class="study-opener"',
                              'id="caso"', 'id="autoevaluacion"', 'id="glosario"'):
                    self.assertEqual(source.count(token), 1, token)
                self.assertIn('class="answer-panel"', source)
                self.assertIn('class="rich-list advanced-glossary"', source)
                self.assertIn('class="worked-example advanced-worked-example"', source)
                self.assertRegex(source, r'(?s)class="common-errors".*?<li><strong>[^<]+</strong><p>[^<]+</p>')
                if 'data-authored-unit="true"' not in source:
                    links = re.findall(r'href="#idea-(\d+)"', source)
                    self.assertTrue(links)
                    self.assertEqual(links, re.findall(r'id="idea-(\d+)"', source))
                if page.name == "unidad-01.html":
                    q = prompts()[page.parents[1].name]["question"]
                    self.assertIn(q, unescape(source))
                    self.assertIn(q, unescape((page.parents[1] / "index.html").read_text(encoding="utf-8")))

    def test_short_questions_are_self_contained_and_escaped(self):
        unit = {"unit": 2, "self_assessment": [
            {"question": "¿Qué demuestra dominio de U2?", "answer": "Repaso"},
            {"question": "¿Qué ocurre si a < b y ambos son positivos?", "expected_answer": "a/b < 1",
             "reasoning": "Divide ambos lados por b."},
        ]}
        result = opener("algebra", unit)
        self.assertIn("a &lt; b", result)
        self.assertIn("a/b &lt; 1", result)
        self.assertIn("Divide ambos", result)
        self.assertNotIn("Repaso", result)
        self.assertIn("a/b &lt; 1", render_self_assessment(unit))

    def test_partial_match_never_drops_the_rest_of_a_paragraph(self):
        unit = {"self_assessment": [{"question": "¿Cuánto?", "answer": "Dos.", "reasoning": "Se duplicó."}]}
        qa = "¿Cuánto? Dos. Se duplicó."
        partial = qa + " Otros detalles <importantes>."
        first, second = render_theory_text(unit, [qa, partial])
        self.assertIn("<summary>¿Cuánto?</summary>", first)
        self.assertIn("<p>Dos. Se duplicó.</p>", first)
        self.assertEqual(unescape(second.strip()), f"<p>{partial}</p>")

    def test_legacy_fields_and_supplement_are_available_without_mutating_sources(self):
        example = {"problem": "Dos medidas", "reasoning": ["Ordenarlas"], "result": "3 < 5",
                   "verification": ["Compara unidades"], "limits": "Misma escala"}
        html = render_worked_examples({"worked_examples": [example]})
        for fragment in ("Dos medidas", "Ordenarlas", "3 &lt; 5", "Compara unidades", "Misma escala"):
            self.assertIn(fragment, html)
        original = {"subject_id": "ecuaciones-diferenciales", "unit": 1, "common_errors": ["Un error"]}
        rendered = render_self_assessment(with_counterexample(original))
        self.assertIn("caudal", rendered)
        self.assertEqual(original["common_errors"], ["Un error"])
