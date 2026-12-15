"""Material y reglas de las misiones. Las respuestas se corrigen en el servidor."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import random
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from advanced_unit_renderer import load_advanced_unit
from study_prompts import with_counterexample

# Specific interactive models attached only to sections that discuss them.
MODELS = {
    "algebra/01/4": "line", "calculo/01/1": "line",
    "fundamentos-biomecanica/01/3": "lever", "tratamiento-digital-imagenes/01/3": "pixels",
    "senales-biomedicas/01/3": "sampling", "sistemas-senales/05/2": "sampling",
    "ecuaciones-diferenciales/01/2": "flow", "biologia-sistemas-modelado-cuantitativo/01/3": "flow",
    "biologia-celular-tisular/01/6": "flow", "arquitectura-computadores/01/1": "bits",
    "bioestadistica/02/1": "mean", "biofisica/01/1": "surface", "nanobiotecnologia/01/1": "surface",
}
LABELS = {"model": "Simulador", "gaps": "Reconstrucción", "pairs": "Conexiones",
          "order": "Secuencia", "errors": "Auditoría", "case": "Caso aplicado"}


def clean(text):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]*>", "", text))).strip()


def manual_sections(source):
    sections = []
    for part in re.findall(r'<section class="section">(.*?)</section>', source, re.S):
        head = re.search(r"<h2>(.*?)</h2>", part, re.S)
        if head and re.match(r"^(?:\d+\.|Introducción|Aplicaciones)", head[1]):
            sections.append({"heading": clean(head[1]), "paragraphs": [
                clean(p) for p in re.findall(r"<p>(.*?)</p>", part, re.S)]})
    return sections


def catalog():
    """Only indexed curriculum paths can be used as lesson identifiers."""
    data = json.loads((ROOT / "data/citonauta_curriculum.json").read_text(encoding="utf-8"))
    units = {}
    for area in data["areas"]:
        for subject in area["subjects"]:
            folder = (ROOT / subject["path"]).parent / "unidades"
            for path in sorted(folder.glob("unidad-*.html")):
                number = path.stem.split("-")[-1]
                key = f'{subject["id"]}/{number}'
                source = path.read_text(encoding="utf-8")
                authored = 'data-authored-unit="true"' in source
                count = len(manual_sections(source)) if authored else source.count("advanced-theory-section")
                units[key] = dict(key=key, subject=subject["title"], area=area["title"],
                                  path="/" + path.relative_to(ROOT).as_posix(), manual=authored, count=count,
                                  title=clean(re.search(r"<h1>(.*?)</h1>", source, re.S)[1]))
    return units


@lru_cache(maxsize=32)
def load_unit(key, path, manual):
    slug, num = key.split("/")
    unit = with_counterexample(load_advanced_unit(ROOT, slug, int(num)))
    if manual:
        source = (ROOT / path.lstrip("/")).read_text(encoding="utf-8")
        unit = {**unit, "theory_sections": manual_sections(source)}
    return unit


def tokens(text):
    return set(re.findall(r"[^\W\d_]{5,}", text.casefold()))


def related(items, title, passage, offset):
    """Rank the unit's own examples by overlap, keeping each source pair intact."""
    head, body = tokens(title), tokens(passage)
    items = items[offset % len(items):] + items[:offset % len(items)]

    def relevance(item):
        words = tokens(str(item))
        return 6 * len(head & words) + len(body & words)

    return sorted(items, key=relevance, reverse=True)


def unique_pairs(items):
    left_seen, right_seen, result = set(), set(), []
    for left, right in items:
        if not left or not right or left.casefold() in left_seen or right.casefold() in right_seen:
            continue
        result.append((left.strip(), right.strip()))
        left_seen.add(left.casefold())
        right_seen.add(right.casefold())
    return result


def paired(kind, title, text, items, rng):
    pairs = unique_pairs(items)[:3]
    options = [b for a, b in pairs]
    rng.shuffle(options)
    if options == [b for a, b in pairs]:
        options = options[1:] + options[:1]
    packet = dict(kind=kind, title=title, prompt=text, left=[a for a, b in pairs], choices=options,
                  hint="Empieza por la pareja que reconozcas. Cada tarjeta solo se usa una vez.")
    return packet, [options.index(b) for a, b in pairs], " · ".join(a for a, b in pairs)


def restore(section, glossary, rng):
    """Select distinctive words from a contiguous excerpt, retaining its exact context."""
    heading = section["heading"]
    paragraphs = section["paragraphs"]
    text = paragraphs[0]
    if len(text) > 510:
        boundary = re.search(r"[.!?] (?=[A-ZÁÉÍÓÚ])", text[280:])
        if boundary:
            text = text[:281 + boundary.start()]
    words = list(re.finditer(r"\b[^\W\d_]{4,}\b", text))
    counts = Counter(match[0].lower() for match in words)
    keys = tokens(heading)
    vocab = tokens(" ".join(term for term, _ in glossary))
    scores = {}
    for match in words:
        word = match[0].lower()
        score = 25 * (word in keys) + 10 * (word in vocab) + min(len(word), 12)
        scores[word] = score - 5 * (counts[word] > 1)
    picks = sorted(scores, key=scores.get, reverse=True)[:3]
    selected = []
    for match in words:
        if match[0].lower() in picks:
            selected.append(match)
            picks.remove(match[0].lower())
    chunks, keys, pos = [], [], 0
    for match in selected:
        chunks.append(text[pos:match.start()])
        keys.append(match[0])
        pos = match.end()
    chunks.append(text[pos:])
    options = keys[:]
    rng.shuffle(options)
    if options == keys:
        options = options[1:] + options[:1]
    packet = dict(kind="gaps", title="Recupera el texto", chunks=chunks, choices=options,
                  prompt="El registro perdió tres palabras. Completa los huecos sin alterar el sentido de la explicación.",
                  hint="Lee la frase completa. Comprueba qué palabras concuerdan en género y número.")
    return packet, [options.index(k) for k in keys], text


def example_stage(example, rng):
    steps = example.get("reasoning_steps") or example.get("steps") or example.get("reasoning")
    if not isinstance(steps, list):
        return None
    steps = list(dict.fromkeys(str(s).strip() for s in steps if str(s).strip()))[:4]
    if len(steps) < 2:
        return None
    target = steps[:]
    rng.shuffle(steps)
    if target == steps:
        steps.reverse()
    result = example.get("interpretation") or example.get("conclusion") or example.get("result")
    return (dict(kind="order", title="Ordena el razonamiento", choices=steps,
                 context=example.get("scenario") or example.get("problem"),
                 prompt="Recupera el orden del ejemplo de la unidad. Puede haber otras formas de resolverlo.",
                 hint="El primer paso del ejemplo es «" + target[0] + "»"),
            [steps.index(t) for t in target], result or target[-1])


def case_stage(examples, rng):
    """Match a concrete situation with its recorded outcome, never medical advice."""
    cases = []
    for item in examples:
        question = item.get("scenario") or item.get("problem")
        steps = item.get("reasoning_steps") or item.get("steps") or item.get("reasoning")
        conclusion = (item.get("answer") or item.get("result") or item.get("solution")
                      or item.get("conclusion") or item.get("interpretation")
                      or item.get("takeaway") or item.get("expected_output"))
        if not conclusion and isinstance(steps, list) and steps:
            conclusion = steps[-1]
        if question and conclusion:
            cases.append((question, conclusion))
    pairs = unique_pairs(cases)
    prompt = "Elige la interpretación o el resultado que corresponde a este caso de la unidad."
    if len(pairs) < 2:
        pairs = unique_pairs([(e.get("scenario") or e.get("problem"), e["title"]) for e in examples])
        prompt = "¿Con qué título del archivo identificarías este caso?"
    question, answer = pairs[0]
    options = pairs[:3]
    rng.shuffle(options)
    card = dict(kind="case", title="Resuelve el caso", prompt=prompt, context=question,
                choices=[value for _, value in options], hint="Identifica la variable, la escala y el objetivo que distingue a este caso de los demás.")
    example = next(e for e in examples if (e.get("scenario") or e.get("problem")) == question)
    feedback = [answer]
    for field in ("interpretation", "verification", "limitations", "limits", "transfer_question"):
        detail = example.get(field)
        if isinstance(detail, list):
            detail = detail[0] if detail else None
        if isinstance(detail, str) and detail.strip() and detail.strip() not in feedback:
            feedback.append(detail.strip())
            if len(feedback) == 3:
                break
    return card, [options.index((question, answer))], " ".join(feedback)


def simulation(model):
    # All exercises use didactic, dimensionally explicit data.
    specifications = {
        "line": ("Ajusta el sensor", "La lectura sube 2 unidades por cada unidad de entrada. Ajusta el desplazamiento para obtener 17 cuando x vale 6.", "Desplazamiento", 0, 10, 5, "17 − 2 × 6 = 5. El desplazamiento mueve toda la recta sin cambiar la pendiente."),
        "lever": ("Equilibra la palanca", "A la izquierda hay 6 N a 4 m del eje. Desplaza la fuerza de 8 N a la derecha hasta equilibrar los momentos.", "Brazo derecho (m)", 1, 8, 3, "Los dos momentos tienen magnitud 24 N·m y sentidos opuestos. La suma es cero."),
        "pixels": ("Mide la imagen", "Un píxel abarca 0,5 mm. Selecciona una banda de 6 mm en esta imagen sintética.", "Ancho (píxeles)", 1, 20, 12, "La banda mide 12 × 0,5 mm. Modificar el zoom de la pantalla conserva la escala original."),
        "sampling": ("Captura la onda", "Una onda sinusoidal de 3 Hz se observa durante un segundo. Busca la menor frecuencia entera de muestreo estrictamente superior al doble de su frecuencia.", "Muestras por segundo", 2, 14, 7, "El doble de 3 es 6. El primer entero superior es 7. A 6 Hz, las muestras de esta onda coinciden con los cruces por cero."),
        "flow": ("Estabiliza el nivel", "En este modelo entran 7 litros por minuto. Ajusta la salida para que el nivel permanezca constante.", "Salida (L/min)", 0, 12, 7, "El cambio neto es entrada menos salida. Cuando se igualan, el volumen permanece constante a pesar del intercambio continuo."),
        "bits": ("Enciende los bits", "Construye el número 13 con los cuatro interruptores de un entero binario sin signo.", "Valor decimal", 0, 15, 13, "8 + 4 + 1 = 13. Los cuatro bits son 1101 de izquierda a derecha."),
        "mean": ("Encuentra el dato perdido", "Tienes los valores 2, 4 y 6. Ajusta el cuarto para obtener una media de 5.", "Cuarto dato", 0, 12, 8, "Para que cuatro valores tengan media 5 deben sumar 20. Ya tienes 12, así que faltan 8."),
        "surface": ("Divide el cubo", "Corta un cubo de lado 1 en cubitos iguales y sepáralos. Triplica la superficie total expuesta sin cambiar el volumen.", "Divisiones por lado", 1, 6, 3, "Con 3 divisiones hay 27 cubitos. Cada uno tiene 1/9 del área del original. Juntos exponen el triple.")
    }
    title, prompt, label, low, high, answer, why = specifications[model]
    packet = dict(kind="model", model=model, title=title, prompt=prompt, label=label, low=low,
                  high=high, initial=low, hint="Observa qué cambia en el gráfico al variar el control una unidad.")
    return packet, [answer], why


@lru_cache(maxsize=128)
def build(key, path, manual, number):
    unit = load_unit(key, path, manual)
    section = unit["theory_sections"][number - 1]
    title = section["heading"]
    text = " ".join(section["paragraphs"])
    code = f"{key}/{number}"
    rng = random.Random(sha256(code.encode()).digest())
    glossary = related([(g["term"], g["definition"]) for g in unit["glossary"]], title, text, number)
    errors = [(e["error"], e.get("correction") or e.get("recovery")) for e in unit["common_errors"]
              if isinstance(e, dict) and e.get("error")]
    examples = related(unit["worked_examples"], title, text, number)
    sequence = example_stage(examples[0], rng)
    deck = [restore(section, glossary, rng),
            paired("pairs", "Conecta los conceptos", "Une cada término de la unidad con su definición.", glossary, rng)]
    if sequence and (number % 2 == 1 or len(errors) < 3):
        deck.append(sequence)
    elif len(unique_pairs(errors)) >= 3:
        deck.append(paired("errors", "Detecta los fallos", "Elige la corrección que corresponde a cada error del informe.",
                           related(errors, title, text, number), rng))
    else:
        deck.append(paired("pairs", "Segunda conexión", "Recupera otros tres conceptos de la unidad.", glossary[3:], rng))
    if number % 2 == 0:
        deck[0], deck[1] = deck[1], deck[0]
    # If the ordering exercise already explored one case, use another one.
    candidates = examples[1:] + examples[:1] if deck[-1][0]["kind"] == "order" else examples
    deck.append(case_stage(candidates, rng))
    if code in MODELS:
        deck.insert(0, simulation(MODELS[code]))
    return deck
