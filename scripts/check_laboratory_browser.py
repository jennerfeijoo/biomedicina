"""Ejecuta contra la aplicación local. Las comprobaciones solo leen datos."""
from argparse import ArgumentParser
import json
from urllib.request import urlopen

from playwright.sync_api import sync_playwright


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--width", type=int, default=390)
    args = parser.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    with urlopen(base + "/api/mapa", timeout=10) as response:
        units = json.load(response)["units"]
    errors = []
    sections = plots = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": args.width, "height": 900}, locale="es-ES",
                                reduced_motion="reduce")
        page.set_default_timeout(10000)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                   and route.request.resource_type not in ("image", "font") else route.abort())
        for index, unit in enumerate(units, 1):
            try:
                page.goto(base + unit["path"], wait_until="domcontentloaded")
                page.locator(".ms-start").wait_for()
                page.locator(".vl-map-link").first.wait_for(state="attached")
                assert page.locator(".vl-map-link").count() == unit["count"]
                sections += unit["count"]
                for i in range(unit["plots"]):
                    if i:
                        page.locator(".vl-select").select_option(str(i))
                    page.locator('.vl-visual[aria-busy="false"]').wait_for()
                    page.wait_for_function("document.querySelector('.vl-plot img').naturalWidth > 0")
                    assert page.locator(".vl-downloads a").count() == 3
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    plots += 1
                page.evaluate("""() => {
                    const el = s => document.querySelector(s);
                    el('[data-view="map"]').click();
                    el('.vl-count').click();
                    if (!el('.vl-evidence h4').textContent) throw Error('Mapa sin contenido');
                    if (document.documentElement.scrollWidth > innerWidth) throw Error('Mapa demasiado ancho');
                    el('[data-view="case"]').click();
                    el('.vl-case .vl-go').click();
                    if (!el('.vl-case-card p').textContent) throw Error('Caso sin texto');
                    if (document.documentElement.scrollWidth > innerWidth) throw Error('Caso demasiado ancho');
                }""")
                if errors:
                    raise RuntimeError(errors)
            except Exception as exc:
                raise RuntimeError(f'{unit["key"]} · {exc}') from exc
            if index % 100 == 0:
                print(f"{index} unidades revisadas", flush=True)
        browser.close()
    print(f"{len(units)} unidades · {sections} apartados · {plots} gráficas")


if __name__ == "__main__":
    main()
