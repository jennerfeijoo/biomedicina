"""Short editorial openers. Assessment content stays in the source unit."""
from functools import cache
from html import escape
import json
import re
from pathlib import Path

PROMPTS = Path(__file__).resolve().parents[1] / "data" / "study_prompts.json"


@cache
def prompts() -> dict:
    return json.loads(PROMPTS.read_text(encoding="utf-8"))


def with_counterexample(unit: dict) -> dict:
    """Supply a worked correction to units whose original pitfalls are plain strings."""
    extra = prompts().get(unit["subject_id"], {}).get("misconceptions", {}).get(str(unit["unit"]))
    if not extra:
        return unit
    return {**unit, "common_errors": [extra, *unit.get("common_errors", [])]}


def suitability(item: dict) -> int:
    """Prefer a short, standalone prediction with an explanation over a recap."""
    q = item["question"].casefold()
    score = 2 if item.get("reasoning") or item.get("explanation") else 0
    if re.search(r"\b(el caso|esta unidad|este ejemplo|este caso|anterior|u\d+|dominio de|la unidad|proyecto final)\b", q):
        score -= 10
    if re.search(r"qué (?:pasa|ocurre|sucede|cambia|pasaría|ocurriría)|por qué|\bsi\b|imagina", q):
        score += 3
    if q.endswith("?") and 30 <= len(q) <= 210:
        score += 2
    return score


def opener(subject: str, unit: dict | None = None) -> str:
    prompt = prompts().get(subject, {})
    if unit and int(unit["unit"]) > 1:
        questions = unit.get("self_assessment", [])
        candidates = [q for q in questions if q.get("question") and (q.get("answer") or q.get("expected_answer"))]
        prompt = max(candidates, key=suitability, default={})
    if not prompt:
        return ""
    question = escape(prompt["question"])
    answer = escape(prompt.get("answer") or prompt["expected_answer"])
    reasoning = escape(prompt.get("reasoning") or prompt.get("explanation") or "")
    more = f"<p>{reasoning}</p>" if reasoning and reasoning != answer else ""
    return (
        '<aside class="study-opener">'
        '<span>Antes de empezar</span>'
        f'<p>{question}</p>'
        '<details><summary>Descubrir la respuesta</summary>'
        f"<p>{answer}</p>{more}</details></aside>"
    )
