"""Verify the attributed 1994 appearances, filters, dating note and saved view."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8765"
DATA = json.loads((ROOT / "data/documentos.json").read_text())


def ready(page):
    page.wait_for_selector('#document-grid[aria-busy="false"]', state="attached")
    page.wait_for_function("!document.documentElement.hasAttribute('data-document-restoring')")


def run():
    with sync_playwright() as playwright:
        for engine in (playwright.chromium, playwright.webkit):
            browser = engine.launch()
            context = browser.new_context(service_workers="block")
            context.route("https://**", lambda route: route.abort())
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"{BASE}/documentos.html")
            ready(page)
            page.select_option("#document-year", "1994")
            assert page.locator(".document-card").count() == 24
            assert "pendiente de cotejo" in page.locator("#document-exam-hint").inner_text()
            assert page.locator("#document-exam option").all_text_contents() == [
                "Todos los exámenes", *(f"Modelo {n}" for n in range(1, 7)),
            ]
            for number in range(1, 7):
                page.select_option("#document-exam", f"modelo {number}")
                cards = page.locator(".document-card")
                assert cards.count() == 4
                expected_url, = {
                    a["pdfUrl"] for record in DATA["documents"] for a in record["appearances"]
                    if a["exam"] == f"1994 Modelo {number}"
                }
                for card in cards.all():
                    assert card.locator(f'a[href="{expected_url}"] .exam-pill').count() == 1
                cards.first.locator(".document-open").click()
                assert "Academia Vélez y Scribd" in page.locator("#document-dialog-content").inner_text()
                page.locator(".document-close").click()
                page.locator("#document-dialog").wait_for(state="hidden")
                page.wait_for_function(
                    "JSON.parse(sessionStorage.getItem('pau-he.documents.view.v1')).dialog === null"
                )
                page.wait_for_function("!location.hash")
            page.reload()
            ready(page)
            assert page.locator("#document-year").input_value() == "1994"
            assert page.locator("#document-exam").input_value() == "modelo 6"
            assert page.locator(".document-card").count() == 4
            page.select_option("#document-year", "2004")
            assert page.locator(".document-card").count() == 24
            assert page.locator("#document-exam-hint").is_hidden()
            page.select_option("#document-exam", "examen 6")
            page.locator(".document-card").first.locator(".document-open").click()
            assert "Academia Vélez y Scribd" not in page.locator("#document-dialog-content").inner_text()
            assert not errors, errors
            context.close()
            browser.close()
    print("OK: 1994 y 2004 comparten fichas, conservan sus apariciones y restauran los filtros.")


if __name__ == "__main__":
    run()
