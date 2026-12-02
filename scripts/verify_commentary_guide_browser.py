"""Verify the commentary guide, its entry points and responsive layout."""
from playwright.sync_api import sync_playwright


BASE = "http://localhost:8765"


def verify():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--disable-gpu"])
        for width in (320, 375, 1440):
            page = browser.new_page(viewport={"width": width, "height": 900}, service_workers="block")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"{BASE}/guia-comentario.html")
            assert page.title().startswith("Cómo hacer un comentario")
            assert page.locator(".guide-card").count() == 2
            assert "4 puntos" in page.locator(".guide-model").inner_text()
            assert page.locator(".guide-model-points strong").all_text_contents() == ["0–2 ptos.", "0–2 ptos."]
            assert "mínimo, 2 párrafos" in page.locator(".guide-separate").inner_text()
            analysis = page.locator(".guide-card-analysis").inner_text()
            for topic in ("Naturaleza y tipo", "Autoría", "Destinatario y finalidad", "Fecha y lugar",
                          "idea principal", "fotografía", "leyenda", "unidades"):
                assert topic in analysis, topic
            context = page.locator(".guide-card-context").inner_text()
            for topic in ("Causas y antecedentes", "Desarrollo", "Consecuencias", "Conclusión y valoración"):
                assert topic in context, topic
            assert "no una regla oficial" in page.locator(".guide-advice").inner_text()
            assert page.locator("#ejemplos details").count() == 2
            for example in page.locator("#ejemplos details").all():
                example.locator("summary").focus()
                page.keyboard.press("Enter")
                assert example.evaluate("element => element.open")
                assert example.locator(".guide-example-body h3").count() == 2
            text_example = page.locator("#ejemplos details").nth(0).locator(".guide-example-body")
            assert "tres brazos" in text_example.inner_text()
            assert "Decreto de Valencia" in text_example.inner_text()
            assert text_example.locator(":scope > p").count() == 7
            image_example = page.locator("#ejemplos details").nth(1).locator(".guide-example-body")
            assert "debilidad institucional" in image_example.inner_text()
            assert "sucesos de La Granja" in image_example.inner_text()
            assert image_example.locator(":scope > p").count() == 8
            assert text_example.locator("p").nth(1).evaluate(
                "element => getComputedStyle(element).textAlign"
            ) == "justify"
            assert image_example.locator("figure").evaluate("""element => {
                const figure = element.getBoundingClientRect();
                const body = element.parentElement.getBoundingClientRect();
                return Math.abs((figure.left + figure.right) - (body.left + body.right)) < 2;
            }""")
            image = page.locator(".guide-example img")
            image.evaluate("element => element.decode()")
            assert image.evaluate("element => element.naturalWidth") == 1280
            assert "no es un cuadro de época" in page.locator("figcaption").inner_text()
            assert page.get_by_role("button", name="Guardar como PDF").count() == 2
            page.evaluate("window.print = () => { window.guidePrintCalled = true; }")
            for button in page.get_by_role("button", name="Guardar como PDF").all():
                button.click()
                assert page.evaluate("window.guidePrintCalled")
                page.evaluate("window.guidePrintCalled = false")
            examples = page.locator("#ejemplos details")
            examples.nth(1).evaluate("element => element.open = false")
            page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
            assert examples.nth(0).evaluate("element => element.open")
            assert examples.nth(1).evaluate("element => element.open")
            page.evaluate("window.dispatchEvent(new Event('afterprint'))")
            assert examples.nth(0).evaluate("element => element.open")
            assert not examples.nth(1).evaluate("element => element.open")
            assert page.locator(".guide-separate").evaluate("""element => {
                const text = element.querySelector("div").getBoundingClientRect();
                const button = element.querySelector(".guide-print").getBoundingClientRect();
                const box = element.getBoundingClientRect();
                return innerWidth <= 700
                    ? button.top >= text.bottom && Math.abs((button.left + button.right) - (box.left + box.right)) < 5
                    : button.left >= text.right && Math.abs((button.top + button.bottom) - (text.top + text.bottom)) < 2;
            }""")
            for link in page.locator(".guide-image-link").all():
                link.click()
                dialog = page.locator(".guide-image-dialog")
                assert dialog.evaluate("element => element.open")
                assert dialog.locator("h2").inner_text() == link.get_attribute("data-title")
                assert dialog.locator("img").evaluate("element => element.decode().then(() => element.naturalWidth > 0)")
                assert dialog.locator(".guide-image-document").get_attribute("href").endswith(
                    "#documento=" + link.get_attribute("data-document")
                )
                page.keyboard.press("Escape")
                assert not dialog.evaluate("element => element.open")
                assert link.evaluate("element => document.activeElement === element")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#theme-toggle").click()
            page.wait_for_function("document.documentElement.dataset.theme === 'dark'")
            assert page.locator("html").get_attribute("data-theme") == "dark"
            page.reload()
            assert page.locator("html").get_attribute("data-theme") == "dark"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            page.close()

        page = browser.new_page(service_workers="block")
        for path in ("index.html", "documentos.html", "mis-documentos.html"):
            page.goto(f"{BASE}/{path}")
            link = page.locator('a[href="guia-comentario.html"]')
            assert link.count() == (2 if path == "index.html" else 1)
        page.goto(f"{BASE}/documentos.html#documento=manifiesto-persas-1814")
        page.wait_for_selector("#document-dialog[open]")
        link = page.locator("#document-dialog .commentary-guide-button")
        assert link.get_attribute("href") == "guia-comentario.html"
        page.locator("#document-dialog .document-guide summary").click()
        link.click()
        page.wait_for_url("**/guia-comentario.html")
        page.locator("#ejemplos details").first.locator("summary").click()
        page.get_by_role("link", name="Abrir el documento en el banco").click()
        page.wait_for_selector("#document-dialog[open]")
        assert page.url.endswith("#documento=manifiesto-persas-1814")
        page.goto(f"{BASE}/guia-comentario.html")
        page.locator("#ejemplos details").nth(1).locator("summary").click()
        page.get_by_role("link", name="Abrir la imagen en el banco").click()
        page.wait_for_selector("#document-dialog[open]")
        assert page.url.endswith("#documento=fernando-vii-isabel-ii-montaje")
        browser.close()
    print("Guía de comentario, ejemplos, enlaces y diseño adaptable: OK")


if __name__ == "__main__":
    verify()
