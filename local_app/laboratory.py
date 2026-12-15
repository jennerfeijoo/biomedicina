"""Vistas de cada unidad y modelos disponibles para el laboratorio local."""
from functools import lru_cache
import inspect
import json
import math
from pathlib import Path
import re

from . import chart, curves
from .engine import load_unit

DIR = Path(__file__).parent
PLOTS = json.loads((DIR / "plots.json").read_text(encoding="utf-8"))
UNITS = json.loads((DIR / "units.json").read_text(encoding="utf-8"))
REFERENCES = {
    "thermal": ("Constante de Boltzmann · NIST", "https://physics.nist.gov/cuu/Constants/Value/k.html"),
    "charge": ("Circuitos RC · OpenStax", "https://openstax.org/books/university-physics-volume-2/pages/10-5-rc-circuits"),
    "half": ("Cinética de primer orden · OpenStax", "https://openstax.org/books/chemistry/pages/12-4-integrated-rate-laws"),
    "flow": ("Flujo laminar · OpenStax", "https://openstax.org/books/college-physics/pages/12-4-viscosity-and-laminar-flow-poiseuilles-law"),
    "spring": ("Elasticidad · OpenStax", "https://openstax.org/books/college-physics-2e/pages/16-1-hookes-law-stress-and-strain-revisited"),
    "interval": ("Intervalos de confianza · NIST", "https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm"),
    "precision": ("Precisión y sensibilidad · scikit-learn", "https://scikit-learn.org/stable/auto_examples/model_selection/plot_precision_recall.html"),
    "contrast_ratio": ("Contraste · W3C", "https://www.w3.org/WAI/GL/wiki/Contrast_ratio"),
    "filter": ("Filtros Butterworth · SciPy", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.butter.html"),
    "overlap": ("Distancia de Dice · SciPy", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.dice.html"),
    "surface": ("Escala y superficie celular · OpenStax", "https://openstax.org/books/biology-ap-courses/pages/4-2-prokaryotic-cells"),
    "diffusion": ("Movimiento browniano · Pomona College", "https://pages.pomona.edu/~ajr04747/Spring2020/Math183/Notes/Math183Spring2020Notes.pdf#page=81"),
}


def checked_number(raw, config):
    p = float(raw)
    if not math.isfinite(p) or not config["low"] <= p <= config["high"]:
        raise ValueError("Fuera de rango")
    ticks = (p - config["low"]) / config["step"]
    if abs(ticks - round(ticks)) > 1e-8:
        raise ValueError("Paso incorrecto")
    return int(p) if p.is_integer() else p


def parameters(query):
    key, name = query["key"][0], query["model"][0]
    if name not in UNITS[key]:
        raise ValueError("Modelo de otra unidad")
    config = PLOTS[name]
    return (name, checked_number(query["p"][0], config),
            checked_number(query.get("ref", [config["default"]])[0], config))


@lru_cache(maxsize=128)
def plot(name, p, ref):
    config = PLOTS[name]
    curve = getattr(curves, name)
    points = chart.series(curve, config, p)
    base = chart.series(curve, config, ref)
    return dict(svg=chart.graph(config, points, base, p, ref), points=points, p=p, ref=ref)


def download(name, p, ref, ext):
    if ext == "csv":
        return chart.table(plot(name, p, ref)["points"], PLOTS[name]).encode("utf-8-sig")
    if ext == "svg":
        return plot(name, p, ref)["svg"].encode()
    if ext != "py":
        raise ValueError("Formato desconocido")
    # Only curated Python functions are exported. No user expressions are evaluated.
    curve = getattr(curves, name)
    source = inspect.getsource(chart) + "\n\n" + inspect.getsource(curve)
    source += f'''

# Cambia el parámetro dentro de los límites indicados en la configuración.
from pathlib import Path
config = {PLOTS[name]!r}
parameter = {p!r}
reference = {ref!r}
points = series({name}, config, parameter)
base = series({name}, config, reference)
stem = f"citonauta_{name}_{{parameter}}"
Path(stem + ".svg").write_text(graph(config, points, base, parameter, reference), encoding="utf-8")
Path(stem + ".csv").write_text(table(points, config), encoding="utf-8-sig", newline="")
print(stem + ".svg", stem + ".csv")
'''
    return source.encode()


def heatmap(sections, glossary):
    """Count literal whole terms in the actual explanatory text, including headings."""
    rows = []
    texts = [" ".join([s["heading"], *s["paragraphs"]]) for s in sections]
    for entry in glossary:
        term = entry["term"].strip()
        if len(term) < 2:
            continue
        pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.I)
        counts = [len(pattern.findall(t)) for t in texts]
        if max(counts):
            rows.append(dict(term=term, definition=entry["definition"], counts=counts))

    # Cover as many sections as possible before filling in repeated concepts.
    result = []
    missing = set(range(len(sections)))
    while rows and len(result) < 8:
        def score(row):
            return sum(row["counts"][i] > 0 for i in missing), sum(row["counts"])
        best = max(rows, key=score)
        rows.remove(best)
        result.append(best)
        missing.difference_update(i for i, count in enumerate(best["counts"]) if count)
    for row in result:
        pattern = re.compile(r"(?<!\w)" + re.escape(row["term"]) + r"(?!\w)", re.I)
        row["examples"] = [
            next((p for p in section["paragraphs"] if pattern.search(p)), "")
            for section in sections
        ]
    return result


def pathway(example):
    """Preserve the source order. Some legacy examples have just a result and a limit."""
    stages = []
    seen = set()

    def add(label, text):
        if isinstance(text, list):
            for entry in text:
                add(label, entry)
        elif isinstance(text, str) and text.strip() and text.strip() not in seen:
            seen.add(text.strip())
            stages.append({"label": label, "text": text.strip()})

    add("Situación", example.get("scenario") or example.get("problem"))
    add("Pregunta", example.get("task"))
    add("Razonamiento", example.get("reasoning_steps") or example.get("steps") or example.get("reasoning"))
    add("Resultado", example.get("answer") or example.get("solution") or example.get("result") or example.get("expected_output"))
    add("Interpretación", example.get("interpretation") or example.get("conclusion") or example.get("takeaway"))
    add("Verificación", example.get("verification"))
    add("Límite", example.get("limitations") or example.get("limits") or example.get("interpretation_limit"))
    add("Para pensar", example.get("transfer_question") or example.get("transfer"))
    return dict(title=example["title"], stages=stages)


@lru_cache(maxsize=64)
def visual_unit(key, path, manual):
    unit = load_unit(key, path, manual)
    sections = unit["theory_sections"]
    topics = []
    for section in sections:
        headline = re.sub(r"^\d+[.)]\s*", "", section["heading"])
        points = section.get("key_points") or [section["paragraphs"][0]]
        topics.append(dict(title=headline, point=points[0]))
    return dict(
        topics=topics, terms=heatmap(sections, unit["glossary"]),
        cases=[pathway(e) for e in unit["worked_examples"]],
        models=[dict(id=name, **PLOTS[name], source=REFERENCES.get(name),
                     code=inspect.getsource(getattr(curves, name))) for name in UNITS[key]],
    )


def export_map(info, ext):
    from . import concept_chart
    key = info["key"]
    data = visual_unit(key, info["path"], info["manual"])
    topics = [topic["title"] for topic in data["topics"]]
    terms = [(row["term"], row["counts"]) for row in data["terms"]]
    title = info["title"]
    if ext == "csv":
        return concept_chart.table(title, topics, terms).encode("utf-8-sig")
    if ext == "svg":
        return concept_chart.graph(title, topics, terms).encode()
    if ext != "py":
        raise ValueError("Formato desconocido")
    source = inspect.getsource(concept_chart)
    source += f'''

# Frecuencias observadas en los títulos y párrafos de esta unidad.
from pathlib import Path
title = {title!r}
topics = {topics!r}
terms = {terms!r}
stem = {"mapa_" + key.replace("/", "_")!r}
Path(stem + ".svg").write_text(graph(title, topics, terms), encoding="utf-8")
Path(stem + ".csv").write_text(table(title, topics, terms), encoding="utf-8-sig", newline="")
print(stem + ".svg", stem + ".csv")
'''
    return source.encode()
