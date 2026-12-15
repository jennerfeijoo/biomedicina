"""Optional offline browser checks for the study UI. See README for setup."""
from argparse import ArgumentParser
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
# This checks the DOM contract against every actual lesson, including the ten
# authored exceptions. No external fonts, images, analytics or CDN scripts.
PROBE = """() => {
    const count = selector => document.querySelectorAll(selector).length;
    const panel = document.querySelector(".study-panel");
    const launch = document.querySelector(".study-launch");
    const topics = [...document.querySelectorAll(".study-tools")];
    const require = (ok, reason) => { if (!ok) throw new Error(reason); };
    require(panel && launch && topics.length, "Falta el lector");
    require(topics.length >= count(".advanced-theory-section"), "Faltan apartados");
    require(count(".advanced-worked-example .study-btn") === count(".advanced-worked-example"),
        "Hay un caso sin acceso a la práctica");
    require(document.documentElement.scrollWidth <= innerWidth, "Desbordamiento horizontal");
    launch.click();
    require(panel.open && count(".study-grid button") === 4, "Falta un modo de práctica");
    panel.querySelector("button.study-close").click();
    for (const tools of topics) {
        tools.firstElementChild.click();
        require(panel.open && panel.querySelector(".study-reading")?.textContent.trim(), "Paso vacío");
        panel.close();
        tools.lastElementChild.click();
        require(panel.open && panel.querySelector(".study-note,.study-choice"), "Reto vacío");
        panel.close();
    }
    const term = document.querySelector(".study-term");
    term.click();
    require(count(".study-meaning") === 1, "Falta definición");
    term.click();
    require(!count(".study-meaning"), "Definición sin cerrar");
    return topics.length;
}"""


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="e.g. chrome or msedge instead of bundled Chromium")
    args = parser.parse_args()
    pages = sorted(ROOT.glob("*/*/unidades/unidad-*.html"))
    errors = []
    sections = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel)
        page = browser.new_page(viewport={"width": 390, "height": 844}, locale="es-ES")
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith("file:")
                   and route.request.url.endswith((".html", "study.js", ".css", ".woff2")) else route.abort())
        for path in pages:
            page.goto(path.as_uri(), wait_until="domcontentloaded")
            try:
                sections += page.evaluate(PROBE)
                if errors:
                    raise RuntimeError(errors)
            except Exception as exc:
                raise RuntimeError(f"{path.relative_to(ROOT)}: {exc}") from exc
        browser.close()
    print(f"{len(pages)} unidades, {sections} apartados revisados.")


if __name__ == "__main__":
    main()
