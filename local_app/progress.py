"""Local progress for one person. We retain counts, never free text or answers."""
from contextlib import closing
from pathlib import Path
import re
import sqlite3

from .engine import MODELS, LABELS, build, load_unit
from .laboratory import UNITS


def stage_count(key, number):
    return 4 + int(f"{key}/{number}" in MODELS)


class Progress:
    def __init__(self, path, catalog):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.catalog = catalog
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS progress (
                    unit TEXT NOT NULL, topic INTEGER NOT NULL, stage INTEGER NOT NULL,
                    attempts INTEGER NOT NULL, done INTEGER NOT NULL, updated TEXT NOT NULL,
                    PRIMARY KEY (unit, topic, stage)
                )""")
            db.commit()

    def rows(self, key=None):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                "SELECT unit,topic,stage,attempts,done FROM progress "
                "WHERE (? IS NULL OR unit = ?) ORDER BY updated DESC, rowid DESC", (key, key)
            ).fetchall()

    def summary(self):
        completed, last = {}, None
        for key, n, stage, attempts, done in self.rows():
            if key not in self.catalog:
                continue
            if last is None:
                last = key
            completed[key] = completed.get(key, 0) + done
        units = []
        for key, info in self.catalog.items():
            total = sum(stage_count(key, n) for n in range(1, info["count"] + 1))
            model = next((i for i in range(1, info["count"] + 1) if f"{key}/{i}" in MODELS), None)
            units.append({**info, "plots": len(UNITS[key]), "model": model, "total": total, "done": completed.get(key, 0), "started": key in completed})
        return {"units": units, "last": last}

    def unit(self, key):
        info = self.catalog[key]
        source = load_unit(key, info["path"], info["manual"])
        rows = self.rows(key)
        topics = []
        for n, section in enumerate(source["theory_sections"], 1):
            passed = [stage for _, i, stage, _, done in rows if n == i and done]
            name = re.sub(r"^\d+[.)]\s*", "", section["heading"])
            topics.append(dict(title=name, number=n, passed=passed, total=stage_count(key, n),
                               model=MODELS.get(f"{key}/{n}")))
        return {**info, "topics": topics, "last": rows[0][1] if rows else None}

    def stage(self, key, topic, step):
        info = self.catalog[key]
        if not (1 <= topic <= info["count"] and 0 <= step < stage_count(key, topic)):
            raise ValueError("Fuera de la unidad")
        return build(key, info["path"], info["manual"], topic)[step]

    def packet(self, key, topic, step):
        card, answers, why = self.stage(key, topic, step)
        return {**card,
                "kindLabel": LABELS[card["kind"]]}

    def check(self, key, topic, step, picks):
        card, answers, why = self.stage(key, topic, step)
        if (not isinstance(picks, list) or len(picks) != len(answers)
                or any(type(p) is not int for p in picks)):
            raise ValueError("Respuesta incompleta")
        if card["kind"] == "model":
            if not card["low"] <= picks[0] <= card["high"]:
                raise ValueError("Control fuera de rango")
        elif card["kind"] == "case":
            if not 0 <= picks[0] < len(card["choices"]):
                raise ValueError("Opción desconocida")
        elif sorted(picks) != list(range(len(answers))):
            raise ValueError("Faltan opciones o hay repeticiones")
        matches = [a == p for a, p in zip(answers, picks)]
        win = all(matches)
        with closing(sqlite3.connect(self.path, timeout=8)) as db, db:
            db.execute("""
                INSERT INTO progress VALUES (?, ?, ?, 1, ?, strftime('%Y-%m-%dT%H:%M:%f','now'))
                ON CONFLICT(unit,topic,stage) DO UPDATE SET
                    attempts = attempts + 1, done = max(done, excluded.done), updated = excluded.updated
            """, (key, topic, step, int(win)))
            tries, = db.execute("SELECT attempts FROM progress WHERE unit=? AND topic=? AND stage=?",
                                (key, topic, step)).fetchone()
        reply = dict(correct=win, matches=matches, attempts=tries)
        if win:
            reply["why"] = why
        elif tries >= 2:
            index = matches.index(False)
            reply["clue"] = {"index": index, "value": answers[index]}
        return reply
