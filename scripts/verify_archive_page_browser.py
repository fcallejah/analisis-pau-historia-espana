"""Verify the standalone archive and its course completeness indicators."""
from playwright.sync_api import sync_playwright


BASE = "http://127.0.0.1:8765"


def run():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(service_workers="block")
        context.route("https://**", lambda route: route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        for path in ("index.html#archivo-orientaciones", "almacen-examenes.html"):
            page.goto(f"{BASE}/{path}")
            heading_link = page.locator("#archivo-orientaciones-title a")
            heading_link.wait_for()
            assert heading_link.get_attribute("href") == "almacen-examenes.html"
            assert heading_link.locator(".ext-icon[aria-hidden=true] path").count() == 1
            buttons = page.locator("#archivo-orientaciones button[aria-haspopup=dialog]")
            assert buttons.count() == 34
            page.wait_for_function(
                "document.querySelectorAll('#archivo-orientaciones button[aria-description]').length === 34"
            )
            for year in range(1994, 2028):
                button = page.get_by_role("button", name=f"Abrir histórico de {year}")
                button.click()
                dialog = page.locator("#archive-dialog")
                page.wait_for_function(
                    "!document.querySelector('#archive-dialog .archive-dialog-content').textContent.includes('Cargando exámenes')"
                )
                lists = dialog.locator(".archive-dialog-content ul")
                orientation = lists.nth(0).locator("a").count()
                exams = lists.nth(1).locator("a").count()
                status = ("Sin material localizado" if not orientation and not exams else
                          "Curso completo" if orientation and exams >= 6 else "Curso parcialmente completo")
                assert button.get_attribute("aria-description") == status, (path, year, status)
                assert ("archive-complete" in (button.get_attribute("class") or "")) == (status == "Curso completo")
                assert ("archive-no-material" in (button.get_attribute("class") or "")) == (status == "Sin material localizado")
                page.keyboard.press("Escape")
            for width in (320, 768, 1280):
                page.set_viewport_size({"width": width, "height": 900})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
        page.goto(f"{BASE}/index.html")
        page.get_by_role("link", name="EXÁMENES Y DIRECTRICES · PDF Almacén de exámenes").click()
        page.wait_for_url("**/almacen-examenes.html")
        assert page.locator("#archivo-orientaciones").is_visible()
        credit = page.locator(".archive-image-credit")
        assert not credit.get_by_text("Imagen de la República:", exact=False).is_visible()
        credit.locator("summary").click()
        assert credit.get_by_role("link", name="Noulas / Wikimedia Commons").is_visible()
        assert credit.get_by_role("link", name="CC BY-SA 3.0").is_visible()
        quick_links = page.get_by_role("navigation", name="Otros recursos de Historia de España")
        for label, destination, image in (
            ("Generador de exámenes", "index.html#generador-examen", "canovas-sagasta-restaurada.png"),
            ("Apuntes y temario", "index.html#apuntes", "bloque-10-republica.jpg"),
            ("Banco de documentos PAU", "documentos.html", "portada-constitucion-1812.png"),
        ):
            link = quick_links.get_by_role("link", name=label)
            assert link.get_attribute("href") == destination
            assert image in link.evaluate("node => getComputedStyle(node).backgroundImage")
            assert page.request.get(f"{BASE}/{destination.split('#')[0]}").ok
        for width in (320, 375, 768, 1280):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            for link in quick_links.locator("a").all():
                assert link.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
        for label, destination in (
            ("Generador de exámenes", "/index.html#generador-examen"),
            ("Apuntes y temario", "/index.html#apuntes"),
            ("Banco de documentos PAU", "/documentos.html"),
        ):
            page.goto(f"{BASE}/almacen-examenes.html")
            page.get_by_role("navigation", name="Otros recursos de Historia de España").get_by_role("link", name=label).click()
            page.wait_for_url(f"{BASE}{destination}")
        page.goto(f"{BASE}/index.html#archivo-orientaciones")
        page.locator("#archivo-orientaciones-title a").click()
        page.wait_for_url("**/almacen-examenes.html")
        page.locator("#archivo-orientaciones-title a").click()
        page.wait_for_url("**/almacen-examenes.html")
        assert page.locator("#archivo-orientaciones").is_visible()

        failing = browser.new_context(service_workers="block")
        failing.route("**/data/documentos.json", lambda route: route.abort())
        failed_page = failing.new_page()
        failed_page.goto(f"{BASE}/almacen-examenes.html")
        failed_page.get_by_text("No se pudo comprobar el estado de los cursos", exact=False).wait_for()
        failing.unroute("**/data/documentos.json")
        failed_page.get_by_role("button", name="Abrir histórico de 2025").click()
        failed_page.locator("#archive-dialog").get_by_role("link", name="Titular ordinaria").wait_for()
        assert failed_page.get_by_role("button", name="Abrir histórico de 2025").get_attribute("aria-description") == "Curso completo"
        assert failed_page.locator(".archive-coverage").inner_text() == "28 de 34 cursos con material"
        failing.close()
        context.close()
        browser.close()
    print("OK: ruta, navegación, estados y errores del almacén.")


if __name__ == "__main__":
    run()
