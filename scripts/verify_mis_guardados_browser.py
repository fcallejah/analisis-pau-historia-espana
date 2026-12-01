"""Verify the unified saved library and independent document ordering."""
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8765"


def verify(browser):
    context = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    page = context.new_page()
    for path in ("documentos.html", "mis-documentos.html"):
        page.goto(f"{BASE}/{path}")
        page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
        block, unit = page.locator("#document-block"), page.locator("#document-unit")
        assert block.locator("option").first.inner_text() == "Todos los bloques (5–12)"
        assert unit.is_disabled()
        block.select_option("7")
        assert unit.is_enabled() and unit.locator('option[value="ii-10"]').count() == 1
        assert unit.locator('option[value="iii-13"]').count() == 0
        unit.select_option("ii-10")
        page.reload()
        page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
        assert block.input_value() == "7" and unit.input_value() == "ii-10"
        key = ("pau-he.documents.view.v1" if path == "documentos.html"
               else "pau-he.documents.saved-view.v1")
        page.add_init_script("""(() => {
            const key = sessionStorage.getItem('test-legacy-unit');
            if (!key) return;
            sessionStorage.removeItem('test-legacy-unit');
            const state = JSON.parse(sessionStorage.getItem(key));
            state.block = '';
            sessionStorage.setItem(key, JSON.stringify(state));
        })()""")
        page.evaluate("key => sessionStorage.setItem('test-legacy-unit', key)", key)
        page.reload()
        page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
        assert block.input_value() == "7" and unit.input_value() == "ii-10"
        page.locator('#document-active-filters [data-filter="Bloque"]').click()
        assert block.input_value() == "" and unit.input_value() == "" and unit.is_disabled()
        block.select_option("7")
        unit.select_option("ii-10")
        block.select_option("12")
        assert unit.is_enabled() and unit.input_value() == ""
        block.select_option("4")
        assert unit.is_disabled()
        block.select_option("")
        assert unit.is_disabled()
    page.goto(f"{BASE}/documentos.html")
    page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
    card = page.locator("#document-grid .document-card:visible").first
    identity = card.get_attribute("data-id")
    card.locator('[data-document-mark="favorite"]').click()

    page.goto(f"{BASE}/index.html")
    page.locator(".block").first.locator("summary").first.click()
    page.locator(".question-list .question-mark-favorite").first.click()
    assert page.locator(".header-tools .saved-nav").inner_text() == "Mis guardados"
    page.locator(".header-tools .saved-nav").click()
    page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
    assert page.locator("#library-documents").is_visible()
    assert page.locator("#library-questions").is_visible()
    assert page.locator(f'#document-grid [data-id="{identity}"]').count() == 1
    assert page.locator("#saved-questions .saved-question").count() == 1
    assert page.locator("#saved-questions .saved-question .gen-sol").count() == 1
    page.get_by_role("button", name="Preguntas cortas", exact=True).click()
    assert page.locator("#library-documents").is_hidden()
    assert page.locator("#library-questions").is_visible()
    page.reload()
    page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
    assert page.locator(f'#document-grid [data-id="{identity}"]').count() == 1
    assert page.locator("#saved-questions .saved-question").count() == 1
    page.goto(f"{BASE}/mis-preguntas.html")
    page.wait_for_url("**/mis-documentos.html?tipo=preguntas")
    assert page.locator("#library-documents").is_hidden()
    assert page.locator("#library-questions").is_visible()
    for width in (320, 390, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.goto(f"{BASE}/documentos.html")
    page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
    frequency = page.locator("#document-frequency-sort")
    recent = page.locator("#document-recent-sort")
    metadata = page.evaluate("""async () => {
      const data = await fetch('data/documentos.json').then(r => r.json());
      const byId = Object.fromEntries(data.documents.map(d => [d.id, d]));
      return Object.fromEntries(data.textGroups.map(group => [group[0], group.flatMap(id => byId[id].appearances)]).concat(
        data.documents.filter(d => !data.textGroups.some(g => g.includes(d.id))).map(d => [d.id, d.appearances])));
    }""")
    def order():
        ids = page.locator("#document-grid section:not(:has(.document-historical-notice)) .document-card").evaluate_all(
            "nodes => nodes.map(n => n.dataset.id)")
        return [(len(metadata.get(i, [])), max([a["year"] for a in metadata.get(i, [])], default=0)) for i in ids]
    recent.click()
    years = [y for _, y in order()]
    assert years == sorted(years, reverse=True)
    frequency.click()
    pairs = order()
    assert pairs == sorted(pairs, reverse=True)
    recent.click()
    counts = [n for n, _ in order()]
    assert counts == sorted(counts, reverse=True)
    page.reload()
    page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
    assert frequency.get_attribute("aria-pressed") == "true"
    assert recent.get_attribute("aria-pressed") == "false"
    page.locator("#document-reset").click()
    assert frequency.get_attribute("aria-pressed") == recent.get_attribute("aria-pressed") == "false"
    context.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--disable-gpu"])
        verify(browser)
        browser.close()
    print("Unified saved library and ordering verified.")
