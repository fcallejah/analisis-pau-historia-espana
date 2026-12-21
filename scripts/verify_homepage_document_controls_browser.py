"""Verify homepage shortcuts and the document-bank controls."""
from playwright.sync_api import sync_playwright


BASE = "http://localhost:8765"


def verify():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--disable-gpu"])
        for width in (320, 375, 768, 900, 901, 1024, 1440, 1920):
            page = browser.new_page(viewport={"width": width, "height": 900}, service_workers="block")
            page.goto(f"{BASE}/index.html")
            if width <= 620:
                exam = page.locator(".exam-generator-nav").bounding_box()
                saved = page.locator(".header-tools .saved-nav").bounding_box()
                assert abs(exam["x"] - saved["x"]) < 1 and abs(exam["width"] - saved["width"]) < 1
                assert exam["y"] >= saved["y"] + saved["height"]
            shortcuts = page.locator("#inicio .hero-shortcuts a")
            assert shortcuts.all_text_contents() == ["Cómo hacer un comentario histórico de 10"]
            assert shortcuts.first.get_attribute("href") == "guia-comentario.html"
            guidelines = page.locator("#inicio .hero-guidelines-link")
            assert guidelines.inner_text() == "Orientaciones oficiales 2026–27"
            assert guidelines.get_attribute("href") == "https://drive.google.com/file/d/1namjFwbxIfKvrgxFEKi5VWmSuj5wOFxa/view"
            assert guidelines.get_attribute("target") == "_blank"
            assert guidelines.locator("svg.ext-icon").count() == 1
            homework = page.locator(".hero-homework")
            assert homework.count() == 1
            assert homework.locator("a").inner_text() == "Deberes para casa"
            assert homework.locator("svg.homework-icon").count() == 1
            assert homework.evaluate("""element => {
                const box = element.getBoundingClientRect();
                const button = element.querySelector('a').getBoundingClientRect();
                return Math.abs(box.left + box.right - button.left - button.right) < 2;
            }""")
            assert homework.evaluate("""element => ['::before', '::after'].every(side =>
                parseFloat(getComputedStyle(element, side).width) > 0
                && getComputedStyle(element, side).height === '1px'
            )""")
            page.evaluate("document.fonts.ready")
            if width > 900:
                page.wait_for_function("document.querySelector('.hero-homework-width').style.getPropertyValue('--homework-width')")
                assert homework.evaluate("""element => {
                    const heading = document.querySelector('#inicio h1');
                    const first = document.createRange();
                    first.selectNodeContents(heading.firstChild);
                    const andalucia = heading.querySelector('.andalucia-title').getBoundingClientRect();
                    let target = andalucia.right;
                    if (Math.abs(first.getBoundingClientRect().top - andalucia.top) > 1) {
                        const range = document.createRange();
                        range.setStart(heading.querySelector('em').firstChild, 0);
                        range.setEnd(heading.querySelector('em').firstChild, 'Historia de'.length);
                        target = range.getBoundingClientRect().right;
                    }
                    const button = element.querySelector('a').getBoundingClientRect();
                    const lineEnd = button.right + parseFloat(getComputedStyle(element).columnGap)
                        + parseFloat(getComputedStyle(element, '::after').width);
                    return Math.abs(lineEnd - target) < 2;
                }""")
            else:
                assert homework.evaluate("""element =>
                    Math.abs(element.getBoundingClientRect().right
                        - element.closest('.hero-homework-width').parentElement.getBoundingClientRect().right) < 2
                """)
            assert shortcuts.first.bounding_box()["y"] >= homework.bounding_box()["y"] + homework.bounding_box()["height"]
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

            page.goto(f"{BASE}/documentos.html")
            assert page.locator(".documents-links a[href='#practica-documentos-modelo']").count() == 0
            assert page.locator(".documents-links a[href='#cobertura']").count() == 0
            guide = page.locator('.documents-links a[href="guia-comentario.html"]')
            assert guide.count() == 1
            assert guide.evaluate("(element) => getComputedStyle(element).backgroundColor") == "rgb(75, 46, 131)"

            search = page.locator("#document-search")
            reset = page.locator("#document-reset")
            search_box = search.bounding_box()
            reset_box = reset.bounding_box()
            assert reset_box["x"] >= search_box["x"] + search_box["width"]
            assert page.locator(".document-results-bar #document-reset").count() == 0
            search.fill("Mariana")
            assert search.input_value() == "Mariana"
            reset.click()
            assert search.input_value() == ""
            assert page.locator("#document-frequency-sort .document-sort-icon path").count() == 2
            assert page.locator("#document-recent-sort .document-calendar-icon text").evaluate(
                "(element) => element.textContent"
            ) == "26"
            calendar = page.locator(".document-calendar-icon")
            assert calendar.evaluate("(element) => getComputedStyle(element).width") == "24px"
            assert calendar.locator("text").get_attribute("y") == "22"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.close()

        page = browser.new_page(service_workers="block")
        page.goto(f"{BASE}/documentos.html#documento=soldadito-espanol-1927")
        page.wait_for_selector("#document-dialog[open]")
        youtube = page.locator("#document-dialog .document-audio-link")
        quote = page.locator("#document-dialog .document-verse")
        button_box = youtube.bounding_box()
        quote_box = quote.bounding_box()
        assert abs((button_box["x"] + button_box["width"] / 2) - (quote_box["x"] + quote_box["width"] / 2)) <= 1
        last_verse_line = quote.locator("p:not(.document-attribution)").last.bounding_box()
        assert button_box["y"] >= last_verse_line["y"] + last_verse_line["height"]
        assert youtube.inner_text() == "Escuchar en YouTube"
        assert youtube.get_attribute("href") == "https://youtu.be/BCi33K4kum8"
        assert youtube.get_attribute("target") == "_blank"
        assert youtube.locator("svg .youtube-icon-background").count() == 1
        assert youtube.evaluate("(element) => getComputedStyle(element).backgroundColor") == "rgb(245, 243, 237)"
        assert youtube.evaluate("(element) => getComputedStyle(element).borderColor") == "rgb(184, 77, 71)"
        assert youtube.locator("svg .youtube-icon-background").evaluate(
            "(element) => getComputedStyle(element).fill"
        ) == "rgb(184, 77, 71)"
        assert youtube.locator("svg .youtube-icon-play").evaluate(
            "(element) => getComputedStyle(element).fill"
        ) == "rgb(255, 255, 255)"
        assert youtube.evaluate("(element) => getComputedStyle(element).boxShadow !== 'none'")
        page.goto(f"{BASE}/documentos.html#documento=godoy-napoleon-montaje-apuntes")
        page.wait_for_selector("#document-dialog[open]")
        crop = page.locator("#document-dialog .doc-image-crop")
        assert crop.count() == 1
        crop_aspect = float(crop.evaluate(
            "(element) => element.style.getPropertyValue('--document-crop-aspect')"
        ))
        assert abs(crop_aspect - 1470 / 1420) < 0.001
        page.locator(".document-guide summary").click()
        page.wait_for_timeout(100)
        page.reload()
        page.wait_for_selector("#document-dialog[open]")
        assert page.locator(".document-guide").evaluate("(element) => element.open")
        browser.close()
    print("Portada, controles del banco y botón YouTube: OK")


if __name__ == "__main__":
    verify()
