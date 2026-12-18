"""Verify selection of document variations in personalized exams."""
from playwright.sync_api import sync_playwright


URL = "http://localhost:8765/index.html"
CONSTITUTION = "constitucion-1812-articulos-2008"


with sync_playwright() as playwright:
    for engine, width in ((playwright.chromium, 320), (playwright.chromium, 1440), (playwright.webkit, 1024)):
        browser = engine.launch()
        page = browser.new_page(viewport={"width": width, "height": 900}, service_workers="block")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(URL)
        page.wait_for_function("() => !document.querySelector('#exam-generate-custom').disabled")
        page.locator("#exam-customizer summary").click()
        page.locator("#exam-custom-include-questions").uncheck()
        selector = page.locator("#exam-custom-a-document-1")
        nav = selector.locator("xpath=following-sibling::div[contains(@class, 'exam-custom-variants')]")
        assert nav.is_hidden()
        selector.select_option(CONSTITUTION)
        assert nav.is_visible()
        previous = nav.get_by_role("button", name="Variación anterior")
        next_button = nav.get_by_role("button", name="Variación siguiente")
        assert previous.is_disabled()
        assert nav.locator("span").inner_text().startswith("Variación 1 de ")
        next_button.click()
        assert nav.locator("span").inner_text().startswith("Variación 2 de ")
        page.locator("#exam-custom-follow-guidelines").uncheck()
        assert nav.locator("span").inner_text().startswith("Variación 2 de ")
        page.locator("#exam-custom-follow-guidelines").check()
        assert nav.locator("span").inner_text().startswith("Variación 2 de ")

        used = {CONSTITUTION}
        for route in ("a", "b"):
            for kind in ("document", "theme"):
                for number in (1, 2):
                    if (route, kind, number) == ("a", "document", 1):
                        continue
                    select = page.locator(f"#exam-custom-{route}-{kind}-{number}")
                    options = select.evaluate("node => [...node.options].map(option => option.value).filter(Boolean)")
                    value = next(value for value in options if kind != "document" or value not in used)
                    if kind == "theme" and number == 2:
                        first = page.locator(f"#exam-custom-{route}-theme-1").input_value()
                        value = next(value for value in options if value != first)
                    select.select_option(value)
                    if kind == "document":
                        used.add(value)
        page.locator("#exam-generate-custom").click()
        page.locator(".exam-paper").wait_for(state="visible")
        saved = page.evaluate("JSON.parse(localStorage.getItem('pau-he-generated-exam-v1'))")
        variant_id = saved["routes"][0]["documentVariantIds"][0]
        assert variant_id != CONSTITUTION
        data = page.request.get("http://localhost:8765/data/documentos.json").json()
        variant = next(record for record in data["documents"] if record["id"] == variant_id)
        actual = page.locator(".exam-route").first.locator(".exam-document").first.locator(".exam-source-text p")
        assert actual.all_text_contents() == [text for text in variant["text"] if text.strip()]
        page.reload()
        page.wait_for_function("() => !document.querySelector('#exam-generate-custom').disabled")
        assert nav.locator("span").inner_text().startswith("Variación 2 de ")
        assert actual.all_text_contents() == [text for text in variant["text"] if text.strip()]
        selector.select_option("decreto-valencia-1814")
        assert nav.is_hidden()
        selector.select_option(CONSTITUTION)
        assert nav.locator("span").inner_text().startswith("Variación 1 de ")
        while next_button.is_enabled():
            next_button.click()
        assert next_button.is_disabled() and previous.is_enabled()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.evaluate("""() => ({
          width: innerWidth, actual: document.documentElement.scrollWidth,
          nodes: [...document.querySelectorAll('body *')].filter(node => node.scrollWidth > node.clientWidth + 2 && node.clientWidth > 0)
            .slice(0, 20).map(node => [node.tagName, node.className, node.clientWidth, node.scrollWidth])
        })
        """)
        assert not errors, errors
        browser.close()

print("OK: variaciones del simulacro, restauración y vista adaptable.")
