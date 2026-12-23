"""Verify personalized and question-free printable exams."""
from playwright.sync_api import sync_playwright


URL = "http://localhost:8765/index.html"
QUESTIONS = [
    "Cuestión personalizada del bloque 1",
    "Cuestión personalizada del bloque 2",
    "Cuestión personalizada del bloque 3",
    "Cuestión personalizada del bloque 4",
]


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(viewport={"width": 1365, "height": 900}, service_workers="block")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(URL, wait_until="domcontentloaded")
    page.wait_for_function(
        "() => !document.querySelector('#exam-generate').disabled"
        " && !document.querySelector('#exam-generate-custom').disabled"
    )
    page.locator("#exam-customizer").locator("summary").click()
    assert page.locator("#exam-custom-follow-guidelines").is_checked()
    assert page.locator("#exam-custom-school-logo").input_value() == ""
    logo_search = page.locator("#exam-custom-school-logo-search")
    logo_search.fill("PICASSO")
    assert page.locator("#exam-custom-school-logo").locator("option").all_text_contents() == [
        "Universidades Públicas de Andalucía", "IES Pablo Picasso"
    ]
    logo_search.fill("sin coincidencias")
    assert page.locator("#exam-custom-school-logo").locator("option").count() == 1
    logo_search.fill("")
    page.locator("#exam-generate-custom").click()
    assert "Escribe las cuatro cuestiones" in page.locator("#exam-generator-error").inner_text()
    assert not page.locator("#exam-generate").is_disabled()
    assert not page.locator("#exam-generate-custom").is_disabled()

    for block in range(1, 5):
        select = page.locator(f"#exam-custom-question-choice-{block}")
        options = select.evaluate("node => [...node.options].map(option => option.value).filter(Boolean)")
        selected_prompt = options[0]
        search = page.locator(f"#exam-custom-question-search-{block}")
        search.fill(selected_prompt[5:15])
        filtered = select.evaluate("node => [...node.options].map(option => option.value).filter(Boolean)")
        assert selected_prompt in filtered and len(filtered) < len(options)
        select.select_option(value=selected_prompt)
        assert page.locator(f"#exam-custom-question-{block}").input_value() == selected_prompt
    for block, prompt in enumerate(QUESTIONS, start=1):
        page.locator(f"#exam-custom-question-{block}").fill(prompt)
    selections = {}
    used_documents = set()
    for route in ("a", "b"):
        for kind in ("document", "theme"):
            for number in (1, 2):
                selector = f"#exam-custom-{route}-{kind}-{number}"
                available = page.locator(selector).evaluate(
                    "node => [...node.options].filter(option => option.value).map(option => ({value: option.value, label: option.textContent}))"
                )
                if kind == "document":
                    value = next(option["value"] for option in available if option["value"] not in used_documents)
                    used_documents.add(value)
                else:
                    value = available[number - 1]["value"]
                label = next(option["label"] for option in available if option["value"] == value)
                search = page.locator(f"{selector}-search")
                search.fill(label[len(label) // 3:len(label) // 3 + 10])
                filtered = page.locator(selector).evaluate(
                    "node => [...node.options].map(option => option.value).filter(Boolean)"
                )
                assert value in filtered and len(filtered) < len(available)
                page.locator(selector).select_option(value=value)
                assert search.input_value() == ""
                selections[selector] = value
    page.locator("#exam-generate-custom").click()
    paper = page.locator(".exam-paper")
    paper.wait_for(state="visible")
    assert page.locator(".exam-paper-status").inner_text() == "SIMULACRO PERSONALIZADO · MATERIAL DE PRÁCTICA"
    assert page.locator(".exam-short-question p").all_text_contents() == QUESTIONS
    for route_index, route in enumerate(page.locator(".exam-route").all()):
        key = "a" if route_index == 0 else "b"
        assert route.locator(".exam-document").evaluate_all(
            "nodes => nodes.map(node => node.dataset.documentId)"
        ) == [selections[f"#exam-custom-{key}-document-{number}"] for number in (1, 2)]
        assert route.locator(".exam-theme").evaluate_all(
            "nodes => nodes.map(node => node.dataset.themeId)"
        ) == [selections[f"#exam-custom-{key}-theme-{number}"] for number in (1, 2)]
    saved = page.evaluate("() => JSON.parse(localStorage.getItem('pau-he-generated-exam-v1'))")
    assert saved["version"] == 2 and saved["mode"] == "custom"

    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !document.querySelector('#exam-generate-custom').disabled")
    assert page.locator(".exam-short-question p").all_text_contents() == QUESTIONS
    assert page.locator("#exam-customizer").evaluate("node => node.open")
    for selector, value in selections.items():
        assert page.locator(selector).input_value() == value
    page.evaluate("""() => {
      const saved = JSON.parse(localStorage.getItem('pau-he-generated-exam-v1'));
      delete saved.followGuidelines;
      delete saved.schoolLogo;
      localStorage.setItem('pau-he-generated-exam-v1', JSON.stringify(saved));
    }""")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !document.querySelector('#exam-generate-custom').disabled")
    assert page.locator("#exam-custom-follow-guidelines").is_checked()
    assert page.locator("#exam-custom-school-logo").input_value() == ""
    for selector, value in selections.items():
        assert page.locator(selector).input_value() == value
    default_logo = page.locator(".exam-logo-cell img")
    default_logo.wait_for(state="visible")
    page.wait_for_function("() => document.querySelector('.exam-logo-cell img').complete")
    default_logo_size = default_logo.bounding_box()

    page.locator("#exam-custom-follow-guidelines").uncheck()
    page.locator("#exam-custom-school-logo").select_option("portada-alta")
    block_materials = page.evaluate("""async () => {
      const {curriculum} = await (await fetch("data/documentos.json")).json();
      return [6, 7].map(block => ({
        themes: curriculum.units.filter(unit => unit.block === block).map(unit => unit.id),
        documents: curriculum.units.filter(unit => unit.block === block).flatMap(unit => unit.documentIds || []),
      }));
    }""")
    free_selections = {}
    for route in ("a", "b"):
        for kind in ("document", "theme"):
            for number in (1, 2):
                selector = f"#exam-custom-{route}-{kind}-{number}"
                available = page.locator(selector).evaluate(
                    "node => [...node.options].map(option => option.value)"
                )
                candidates = block_materials[number - 1]["documents" if kind == "document" else "themes"]
                value = next(value for value in candidates if value in available)
                page.locator(selector).select_option(value=value)
                free_selections[selector] = value
    page.locator("#exam-generate-custom").click()
    page.locator("#exam-confirm-dialog").get_by_role("button", name="Sí, generar otro").click()
    assert page.locator(".exam-logo-cell img").get_attribute("alt") == "IES Portada Alta"
    page.wait_for_function("() => document.querySelector('.exam-logo-cell img').complete && document.querySelector('.exam-logo-cell img').naturalWidth > 0")
    logo_size = page.locator(".exam-logo-cell img").bounding_box()
    assert abs(logo_size["width"] - default_logo_size["width"]) < 1
    assert abs(logo_size["height"] - default_logo_size["height"]) < 1
    for route in ("a", "b"):
        section = page.locator(f'.exam-route[data-route="{route.upper()}"]')
        for kind in ("document", "theme"):
            assert section.locator(f".exam-{kind}").evaluate_all(
                f"nodes => nodes.map(node => node.dataset.{kind}Id)"
            ) == [free_selections[f"#exam-custom-{route}-{kind}-{number}"] for number in (1, 2)]
    saved = page.evaluate("() => JSON.parse(localStorage.getItem('pau-he-generated-exam-v1'))")
    assert saved["followGuidelines"] is False and saved["schoolLogo"] == "portada-alta"
    page.emulate_media(media="print")
    assert page.locator(".exam-logo-cell img").evaluate("node => node.complete && node.naturalWidth > 0")
    assert page.pdf(prefer_css_page_size=True).startswith(b"%PDF-")
    page.emulate_media(media="screen")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !document.querySelector('#exam-generate-custom').disabled")
    assert not page.locator("#exam-custom-follow-guidelines").is_checked()
    assert page.locator("#exam-custom-school-logo").input_value() == "portada-alta"
    assert page.locator(".exam-logo-cell img").get_attribute("alt") == "IES Portada Alta"
    page.evaluate("""() => {
      const saved = JSON.parse(localStorage.getItem('pau-he-generated-exam-v1'));
      saved.schoolLogo = true;
      localStorage.setItem('pau-he-generated-exam-v1', JSON.stringify(saved));
    }""")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !document.querySelector('#exam-generate-custom').disabled")
    assert page.locator("#exam-custom-school-logo").input_value() == "portada-alta"
    assert page.locator(".exam-logo-cell img").get_attribute("alt") == "IES Portada Alta"
    for logo_id, name in (("pablo-picasso", "IES Pablo Picasso"), ("las-lagunas", "IES Las Lagunas")):
        page.locator("#exam-custom-school-logo").select_option(logo_id)
        page.locator("#exam-generate-custom").click()
        page.locator("#exam-confirm-dialog").get_by_role("button", name="Sí, generar otro").click()
        image = page.locator(".exam-logo-cell img")
        assert image.get_attribute("alt") == name
        page.wait_for_function("() => document.querySelector('.exam-logo-cell img').complete && document.querySelector('.exam-logo-cell img').naturalWidth > 0")
        page.emulate_media(media="print")
        assert page.pdf(prefer_css_page_size=True).startswith(b"%PDF-")
        page.emulate_media(media="screen")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function("() => !document.querySelector('#exam-generate-custom').disabled")
        assert page.locator("#exam-custom-school-logo").input_value() == logo_id
        assert page.locator(".exam-logo-cell img").get_attribute("alt") == name
    for selector, value in free_selections.items():
        assert page.locator(selector).input_value() == value
    page.locator("#exam-custom-follow-guidelines").check()
    assert page.locator("#exam-custom-a-theme-1").input_value() == ""
    assert page.locator("#exam-custom-b-document-1").input_value() == ""
    for selector, value in selections.items():
        page.locator(selector).select_option(value=value)
    page.locator("#exam-custom-school-logo").select_option("")

    page.locator("#exam-custom-include-questions").uncheck()
    assert page.locator("#exam-custom-question-fields").is_hidden()
    page.locator("#exam-generate-custom").click()
    page.locator("#exam-confirm-dialog").get_by_role("button", name="Sí, generar otro").click()
    assert page.locator(".exam-short-questions, .exam-common, .exam-common-title").count() == 0
    assert page.locator(".exam-block-intro").inner_text() == (
        "El examen consta de DOS BLOQUES (DOCUMENTO Y TEMA) que deberán responderse según lo indicado"
    )
    assert "Todas las respuestas deben escribirse" in page.locator(".exam-paper-instructions td").nth(1).inner_text()
    assert page.locator(".exam-paper-instructions td").last.inner_text().endswith("los dos bloques hasta 1 punto.")
    saved = page.evaluate("() => JSON.parse(localStorage.getItem('pau-he-generated-exam-v1'))")
    assert saved["version"] == 2 and saved["questions"] == []
    page.emulate_media(media="print")
    assert page.locator(".exam-customizer").evaluate("node => getComputedStyle(node).display === 'none'")
    assert page.locator(".exam-paper").evaluate("node => getComputedStyle(node).boxShadow === 'none'")
    assert page.pdf(prefer_css_page_size=True).startswith(b"%PDF-")
    page.emulate_media(media="screen")

    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !document.querySelector('#exam-generate-custom').disabled")
    assert page.locator(".exam-short-questions, .exam-common").count() == 0
    assert not page.locator("#exam-custom-include-questions").is_checked()
    for selector, value in selections.items():
        assert page.locator(selector).input_value() == value
    page.set_viewport_size({"width": 320, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert page.locator("#exam-custom-school-logo-search").is_visible()
    assert page.locator("#exam-custom-school-logo").is_visible()
    page.locator("#exam-generate").click()
    page.locator("#exam-confirm-dialog").get_by_role("button", name="Sí, generar otro").click()
    assert page.locator(".exam-paper-status").inner_text() == "SIMULACRO ALEATORIO · MATERIAL DE PRÁCTICA"
    assert page.locator(".exam-short-question").count() == 4
    assert page.evaluate("() => JSON.parse(localStorage.getItem('pau-he-generated-exam-v1')).version") == 1
    random_questions = page.locator(".exam-short-question p").all_text_contents()
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !document.querySelector('#exam-generate').disabled")
    assert page.locator(".exam-paper-status").inner_text() == "SIMULACRO ALEATORIO · MATERIAL DE PRÁCTICA"
    assert page.locator(".exam-short-question p").all_text_contents() == random_questions
    assert not errors, errors
    browser.close()

print("OK: simulacro personalizado, restauración, omisión de cuestiones e impresión.")
