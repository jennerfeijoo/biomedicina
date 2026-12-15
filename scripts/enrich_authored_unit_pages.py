#!/usr/bin/env python3
"""Enrich registered authored unit pages without replacing their manual prose.

Only missing pedagogical blocks are added, using text already present in the
validated advanced unit JSON. Explicit markers make the transformation
idempotent and auditable.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from site_metadata import add_metadata
from study_prompts import opener
from advanced_unit_renderer import render_glossary, render_self_assessment, render_worked_examples

ROOT = Path(__file__).resolve().parents[1]
CURRICULUM_PATH = ROOT / "data" / "citonauta_curriculum.json"
OVERRIDES_PATH = ROOT / "data" / "authored_unit_overrides.json"
ADVANCED_ROOT = ROOT / "data" / "generated_units"
START_MARKER = "<!-- authored-unit-enrichment:start -->"
END_MARKER = "<!-- authored-unit-enrichment:end -->"
BLOCK_RE = re.compile(
    rf"\s*{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}\s*",
    re.DOTALL,
)


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.relative_to(ROOT)}: la raíz debe ser un objeto")
    return data


def course_directories() -> dict[str, Path]:
    curriculum = load_json(CURRICULUM_PATH)
    result: dict[str, Path] = {}
    for area in curriculum.get("areas", []):
        for subject in area.get("subjects", []):
            subject_id = str(subject.get("id", "")).strip()
            course_path = str(subject.get("path", "")).strip()
            if subject_id and course_path:
                result[subject_id] = (ROOT / course_path).parent
    return result


def override_keys() -> list[tuple[str, int]]:
    data = load_json(OVERRIDES_PATH)
    keys: list[tuple[str, int]] = []
    for entry in data.get("overrides", []):
        if not isinstance(entry, dict):
            continue
        subject_id = str(entry.get("subject_id", "")).strip()
        for raw_unit in entry.get("units", []):
            keys.append((subject_id, int(raw_unit)))
    return keys


def expected_page(original: str, unit: dict[str, Any]) -> str:
    cleaned = BLOCK_RE.sub("\n", original)
    cleaned = re.sub(r'\s*<aside class="study-opener">.*?</aside>\s*', "\n", cleaned, flags=re.S)
    opening = opener(unit["subject_id"], unit)
    cleaned = re.sub(r"</article>\s*", lambda _: f"</article>\n{opening}\n", cleaned, count=1)
    if 'data-authored-unit="true"' not in cleaned:
        cleaned = cleaned.replace(
            '<main id="contenido"',
            '<main id="contenido" data-authored-unit="true"',
            1,
        )
    if "</main>" not in cleaned or not unit.get("self_assessment"):
        raise ValueError("la página requiere un contenido principal y preguntas con respuesta")
    # Keep manual open questions as written. They are separate from the
    # advanced questions with explanations and should not suppress them.
    blocks = [
        ("caso", "Ejemplos y casos resueltos", render_worked_examples(unit)),
        ("autoevaluacion", "Autoevaluación con respuestas", render_self_assessment(unit)),
        ("glosario", "Glosario disciplinar", render_glossary(unit)),
    ]
    content = "\n".join(
        f'<section class="section" id="{key}"><div class="section-header"><h2>{title}</h2></div>\n{body}\n</section>'
        for key, title, body in blocks
    )
    block = f"\n{START_MARKER}\n{content}\n{END_MARKER}\n"
    cleaned = cleaned.replace("</main>", block + "</main>", 1)
    return "\n".join(line.rstrip() for line in cleaned.splitlines()).rstrip() + "\n"


def process(check: bool) -> tuple[int, list[str]]:
    directories = course_directories()
    changed = 0
    errors: list[str] = []
    for subject_id, unit_number in override_keys():
        course_dir = directories.get(subject_id)
        if course_dir is None:
            errors.append(f"{subject_id}: no existe ruta curricular")
            continue
        page_path = course_dir / "unidades" / f"unidad-{unit_number:02d}.html"
        unit_path = ADVANCED_ROOT / subject_id / f"unit-{unit_number:02d}.json"
        if not page_path.exists() or not unit_path.exists():
            errors.append(f"{subject_id}/unidad-{unit_number:02d}: falta HTML o JSON avanzado")
            continue
        try:
            original = page_path.read_text(encoding="utf-8")
            unit = load_json(unit_path)
            expected = add_metadata(expected_page(original, unit), page_path.relative_to(ROOT).as_posix())
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
            errors.append(f"{page_path.relative_to(ROOT)}: {error}")
            continue
        if expected != original:
            changed += 1
            if check:
                errors.append(f"página autoral desactualizada: {page_path.relative_to(ROOT)}")
            else:
                page_path.write_text(expected, encoding="utf-8")
                print(f"[ok] enriquecida: {page_path.relative_to(ROOT)}")
    return changed, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincroniza bloques faltantes en páginas autorales registradas.")
    parser.add_argument("--check", action="store_true", help="No escribe y falla si hay deriva.")
    args = parser.parse_args()
    changed, errors = process(args.check)
    if errors:
        print("Errores de sincronización autoral:\n")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Sincronización autoral completada. Páginas modificadas: {changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
