"""Prueba opcional de la aplicación local en Chrome con un perfil desechable."""
from pathlib import Path
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import make_server


def exercise(page, server):
    base = f"http://127.0.0.1:{server.server_port}"
    page.set_default_timeout(8000)
    page.route("https://**", lambda route: route.abort())
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    locate = page.locator

    def check_layout():
        assert page.evaluate("""document.documentElement.scrollWidth <= innerWidth &&
                [...document.querySelectorAll('dialog[open]')].every(x => x.scrollWidth <= x.clientWidth)""")

    page.goto(base)
    locate('.premium-button[href="#atlas"]').click()
    points = 0
    tabs = locate("[data-atlas-select]").all()
    assert len(tabs) == 6
    for tab in tabs:
        tab.click()
        scene = locate("[data-atlas-scene]:visible")
        for pin in scene.locator(".atlas-point").all():
            pin.scroll_into_view_if_needed()
            start = page.evaluate("window.scrollY")
            pin.click()
            assert abs(page.evaluate("window.scrollY") - start) < 2
            assert pin.get_attribute("aria-current") == "true"
            assert scene.locator(".atlas-readout h4").inner_text()
            points += 1
        check_layout()
    assert points == 23

    page.goto(base + "/misiones/")
    locate(".ms-course").first.wait_for()
    check_layout()
    locate("#ms-group").select_option("models")
    models = [u for u in server.progress.summary()["units"] if u["model"]]
    assert locate(".ms-row").count() == len(models)
    for unit in models:
        key, topic = unit["key"], unit["model"]
        page.goto(base + unit["path"] + "#mision-" + str(topic))
        locate(".ms-display").wait_for()
        check_layout()
        card, answers, _ = server.progress.stage(key, topic, 0)
        locate(".ms-check").click()
        locate(".ms-feedback strong").wait_for()
        assert not locate(".ms-success").count()
        if card["model"] == "bits":
            for bit in range(4):
                if answers[0] & (8 >> bit):
                    locate(".ms-slider button").nth(bit).click()
        else:
            locate("#ms-adjust").fill(str(answers[0]))
        locate(".ms-check").click()
        locate(".ms-success").wait_for()
        assert 0 in server.progress.unit(key)["topics"][topic - 1]["passed"]

    page.goto(base + "/ciencias-basicas/algebra/unidades/unidad-01.html")
    locate(".ms-start").click()
    locate(".ms-path").first.click()
    locate(".ms-rail button").first.click()
    for step in range(4):
        _, answers, _ = server.progress.stage("algebra/01", 1, step)
        locate(".ms-objective").wait_for()
        check_layout()
        for option in answers:
            locate(".ms-option").nth(option).click()
        locate(".ms-check").click()
        locate(".ms-success").wait_for()
        locate(".ms-controls .ms-primary").click()
    assert "completada" in locate("#ms-title").inner_text().lower()
    page.keyboard.press("Escape")
    locate(".ms-window").wait_for(state="hidden")
    page.reload()
    locate(".ms-start").wait_for()
    assert "5/21" in locate(".ms-start").inner_text()
    assert not errors, errors
    print(f'{page.viewport_size["width"]} px · {points} puntos, {len(models)} simuladores y misión completa')


def main():
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        server = make_server(0, Path(folder) / "test.sqlite3")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = pw.chromium.launch(channel="chrome")
            for width, height in ((1440, 1000), (390, 844)):
                page = browser.new_page(viewport={"width": width, "height": height},
                                        locale="es-ES", reduced_motion="reduce")
                exercise(page, server)
                page.close()
            browser.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    main()
