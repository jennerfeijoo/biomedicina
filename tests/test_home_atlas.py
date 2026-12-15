"""Verify the atlas configuration, static fallback and curriculum links."""
import json
from html.parser import HTMLParser
from pathlib import Path
import unittest
import subprocess

ROOT = Path(__file__).resolve().parents[1]

class AtlasHTML(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids, self.hrefs, self.images, self.scenes = [], [], [], []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            self.hrefs.append(a.get("href", ""))
        if tag == "img":
            self.images.append(a.get("src", ""))
        if "data-atlas-scene" in a:
            self.scenes.append(a["data-atlas-scene"])
            assert "hidden" not in a

class AtlasTests(unittest.TestCase):
    def test_atlas_configuration_and_public_links(self):
        data = json.loads((ROOT / "data/home-atlas.json").read_text(encoding="utf-8"))
        curriculum = json.loads((ROOT / "data/citonauta_curriculum.json").read_text(encoding="utf-8"))
        subjects = {s["id"]: s["path"] for a in curriculum["areas"] for s in a["subjects"]}
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        atlas = AtlasHTML(html.split("<!-- home-atlas:start -->", 1)[1].split("<!-- home-atlas:end -->", 1)[0])
        scenes = data["scenes"]
        self.assertEqual(len(scenes), 6)
        self.assertEqual(atlas.scenes, [s["id"] for s in scenes])
        self.assertEqual(len(atlas.ids), len(set(atlas.ids)))
        all_subjects = set()
        for scene in scenes:
            self.assertTrue((ROOT / scene["image"]).is_file())
            self.assertIn(scene["image"], atlas.images)
            self.assertIn("#atlas-" + scene["id"], atlas.hrefs)
            for point in scene["points"]:
                anchor = "atlas-" + scene["id"] + "-" + point["id"]
                self.assertIn(anchor, atlas.ids)
                self.assertIn("#" + anchor, atlas.hrefs)
                self.assertTrue(0 < point["x"] < 100 and 0 < point["y"] < 100)
                self.assertGreaterEqual(len(set(point["subjects"])), 2)
                for subject in point["subjects"]:
                    all_subjects.add(subject)
                    self.assertIn(subjects[subject], atlas.hrefs)
                    self.assertTrue((ROOT / subjects[subject]).is_file())
        self.assertGreaterEqual(len(all_subjects), 30)
        for href in atlas.hrefs:
            if href.startswith("#"):
                self.assertIn(href[1:], atlas.ids)

    def test_interaction_does_not_jump_to_fragment(self):
        subprocess.run(["node", str(ROOT / "tests" / "home_atlas_interaction.cjs")],
                       cwd=ROOT, check=True)

    def test_hero_preview_keeps_native_fallback(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="hero-atlas-panel"', html)
        self.assertIn('aria-label="Explorar la célula" hidden', html)
        for name in ("membrana", "nucleo", "mitocondria"):
            self.assertIn('href="#atlas-celula-' + name + '"', html)
