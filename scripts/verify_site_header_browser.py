"""Verify the shared navigation on each regular page and at narrow widths."""
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8765"
PAGES = ["index.html", "documentos.html", "mis-documentos.html", "guia-comentario.html",
         "almacen-examenes.html", "creditos-mapa.html",
         *[path.relative_to(ROOT).as_posix() for path in sorted((ROOT / "apuntes").glob("bloque-*.html"))]]


def run():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(service_workers="block", reduced_motion="reduce")
        context.route("https://**", lambda route: route.abort())
        page = context.new_page()
        for path in PAGES:
            page.goto(f"{BASE}/{path}", wait_until="domcontentloaded")
            header = page.locator(".site-header")
            assert header.count() == 1, path
            exam = header.get_by_role("link", name="Generar examen")
            saved = header.get_by_role("link", name="Mis guardados")
            assert exam.evaluate("node => new URL(node.href).pathname.endsWith('/index.html') && new URL(node.href).hash === '#generador-examen'"), path
            assert saved.evaluate("node => new URL(node.href).pathname.endsWith('/mis-documentos.html')"), path
            assert header.locator('a[href="https://dle.rae.es"]').count() == 1
            assert header.locator('a[href="https://x.com/RAEinforma"]').count() == 1
            assert header.locator('a[href="https://forms.gle/QoCjZw2A3EdgHps8A"]').count() == 1
            assert header.locator("#theme-toggle").count() == 1
            for width in (320, 375, 768, 1024, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                boxes = []
                for item in header.locator("a, button").all():
                    assert item.is_visible(), (path, width, item.get_attribute("class"))
                    box = item.bounding_box()
                    assert box["x"] >= -1 and box["x"] + box["width"] <= width + 1, (path, width, box)
                    for other in boxes:
                        overlap_x = min(box["x"] + box["width"], other["x"] + other["width"]) - max(box["x"], other["x"])
                        overlap_y = min(box["y"] + box["height"], other["y"] + other["height"]) - max(box["y"], other["y"])
                        assert overlap_x <= 1 or overlap_y <= 1, (path, width, box, other)
                    boxes.append(box)
                if width <= 620:
                    a, b = exam.bounding_box(), saved.bounding_box()
                    assert abs(a["x"] - b["x"]) < 1 and abs(a["width"] - b["width"]) < 1, (path, width, a, b)
            page.set_viewport_size({"width": 375, "height": 900})
            page.locator("#theme-toggle").click()
            assert page.locator("#theme-toggle").get_attribute("aria-pressed") == "true", path
            page.locator("#theme-toggle").click()
            assert page.locator("#theme-toggle").get_attribute("aria-pressed") == "false", path
        page.goto(f"{BASE}/almacen-examenes.html")
        page.get_by_role("link", name="Generar examen", exact=True).click()
        page.wait_for_url(f"{BASE}/index.html#generador-examen")
        page.goto(f"{BASE}/apuntes/bloque-1.html")
        page.get_by_role("link", name="Generar examen", exact=True).click()
        page.wait_for_url(f"{BASE}/index.html#generador-examen")
        context.close()
        browser.close()
    print("OK: cabecera compartida, enlaces y modo oscuro.")


if __name__ == "__main__":
    run()
