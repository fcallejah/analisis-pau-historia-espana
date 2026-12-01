"""Verify local homework, new materials and crawler-friendly document links."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8765"
ROOT = Path(__file__).resolve().parents[1]
KEY = "pau-he.documents.homework.v1"
CONSTITUTION = "constitucion-1812-articulos-2008"


def ready(page, identity=""):
    page.goto(f"{BASE}/documentos.html" + (f"#documento={identity}" if identity else ""))
    page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
    if identity:
        page.wait_for_selector("#document-dialog[open]")
    elif page.locator("#document-dialog[open]").count():
        page.locator(".document-close").click()


def saved(page):
    return page.evaluate("key => JSON.parse(localStorage.getItem(key))", KEY)


def verify():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--disable-gpu"])
        context = browser.new_context(viewport={"width": 375, "height": 812}, service_workers="block")
        page = context.new_page()
        ready(page)
        assert page.locator("#homework-list .homework-open").count() == 1
        assert "Constitución" in page.locator("#homework-list").inner_text()
        page.locator("#homework-list input").check()
        page.reload()
        page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
        assert page.locator("#homework-list input").is_checked()
        assert saved(page) == {"version": 1, "items": [{"id": CONSTITUTION, "done": True}]}

        identity = "canovas-sagasta-afectisimo"
        ready(page, identity)
        assert page.locator(".document-homework-add").count() == 0
        assert page.locator("#document-dialog .commentary-guide-button").count() == 1
        assert page.get_by_role("link", name="Ver imagen sin restaurar").get_attribute("href") == "assets/documentos/canovas-sagasta-afectisimo.png"
        caption = page.locator("#document-dialog .document-exam-caption")
        assert "Caricatura de la revista satírica El Loro (1882)." in caption.inner_text()
        assert caption.locator("em").inner_text() == "El Loro"
        page.locator(".document-close").click()
        assert page.locator("#homework-list .homework-remove").count() == 0

        other = context.new_page()
        ready(other)
        other.locator("#homework-list input").uncheck()
        page.wait_for_function("!document.querySelector('#homework-list input').checked")
        page.reload()
        page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
        assert not page.locator("#homework-list input").is_checked()
        page.evaluate("key => localStorage.setItem(key, JSON.stringify({version: 1, items: []}))", KEY)
        page.reload()
        page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
        assert page.locator("#homework-list input").count() == 1
        assert not page.locator("#homework-list input").is_checked()
        page.evaluate("""({key, identity}) => localStorage.setItem(key, JSON.stringify({
          version: 1, items: [{id: identity, done: true}]
        }))""", {"key": KEY, "identity": identity})
        page.reload()
        page.wait_for_selector("#document-grid[aria-busy=false]", state="attached")
        assert page.locator("#homework-list input").count() == 1
        assert not page.locator("#homework-list input").is_checked()
        page.locator("#homework-list input").check()
        assert saved(page)["items"] == [{"id": identity, "done": True}, {"id": CONSTITUTION, "done": True}]

        page.evaluate("key => localStorage.setItem(key, 'invalid')", KEY)
        ready(page)
        assert "Constitución" in page.locator("#homework-list").inner_text()
        assert page.locator("#homework-list input").is_disabled()
        assert "no se han sobrescrito" in page.locator("#document-storage-status").inner_text()
        assert page.evaluate("key => localStorage.getItem(key)", KEY) == "invalid"
        page.evaluate("key => localStorage.removeItem(key)", KEY)
        ready(page)
        page.evaluate("""() => {
            const original = Storage.prototype.setItem;
            Storage.prototype.setItem = function(key, value) {
                if (key === 'pau-he.documents.homework.v1') throw new DOMException('Full', 'QuotaExceededError');
                return original.call(this, key, value);
            };
        }""")
        page.locator("#homework-list input").click()
        assert not page.locator("#homework-list input").is_checked()
        assert page.evaluate("key => localStorage.getItem(key)", KEY) is None
        assert "No se pudieron guardar los deberes" in page.locator("body").inner_text()

        ready(page, "miembros-cortes-cadiz")
        pills = page.locator("#document-dialog-content > .document-exams .exam-pill").all_inner_texts()
        assert [int(text[:4]) for text in pills] == [2001, 2006, 2008, 2010, 2010, 2012, 2013]
        assert "Modelo orientaciones" in pills[3] and "Reserva" in pills[4]
        page.locator(".document-close").click()
        card_pills = page.locator('.document-card[data-id="miembros-cortes-cadiz"] .document-exams .exam-pill').all_inner_texts()
        assert card_pills == pills

        identity = "misa-campana-ejercito-norte-ferrer-dalmau"
        for block, unit in (("5", "ii-3"), ("6", "ii-4")):
            page.locator("#document-block").select_option(block)
            page.locator("#document-unit").select_option(unit)
            assert page.locator(f'.document-card[data-id="{identity}"]').count() == 1
        page.locator("#document-block").select_option("")
        assert page.locator(f'.document-card[data-id="{identity}"]').count() == 1

        for width in (320, 375, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            ready(page)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for identity in ("goya-tres-de-mayo", "miembros-cortes-cadiz",
                             "mapa-ferrocarriles-siglo-xix", "proyecto-reparto-portugal-1807"):
                ready(page, identity)
                images = page.locator("#document-dialog .document-full-source img, #document-dialog .document-full-source object")
                assert images.count() == 1, (identity, images.count())
                if images.evaluate("node => node.tagName === 'OBJECT'"):
                    page.wait_for_function("document.querySelector('#document-dialog .document-full-source object')?.contentDocument?.querySelector('svg')")
                else:
                    images.evaluate("img => img.decode()")
                    assert images.evaluate("img => img.naturalWidth > 0")
            for identity in ("godoy-napoleon-montaje-apuntes", "jose-i-retrato-apuntes",
                             "guerra-independencia-mapa-apuntes", "manifiesto-persas-portada-apuntes",
                             "independencias-americanas-mapa-apuntes", "mariana-pineda-en-capilla",
                             "sucesion-fernando-vii-montaje-apuntes", "misa-campana-ejercito-norte-ferrer-dalmau"):
                ready(page, identity)
                assert "Elaboración propia · puede caer" in page.locator("#document-dialog").inner_text()
                assert "sin apariciones en la PAU" in page.locator("#document-dialog").inner_text()
                image = page.locator("#document-dialog .document-full-source img").first
                image.evaluate("img => img.decode()")
                assert image.evaluate("img => img.naturalWidth > 0")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            ready(page, "soldadito-espanol-1927")
            verse = page.locator("#document-dialog .document-verse p").first
            assert "Tu novia morena" in verse.inner_text()
            assert verse.evaluate("node => getComputedStyle(node).whiteSpace") == "pre-line"
            attribution = page.locator("#document-dialog .document-attribution")
            assert "Versionado en la película La bola negra (2026)." in attribution.inner_text()
            assert attribution.locator("em").last.inner_text() == "La bola negra"
            assert "aportado por el usuario" not in attribution.inner_text()
            audio = page.get_by_role("link", name="Escuchar en YouTube")
            assert audio.is_visible() and audio.get_attribute("href") == "https://youtu.be/BCi33K4kum8"
            assert audio.get_attribute("target") == "_blank"
            page.locator("#document-dialog .document-guide summary").click()
            page.evaluate("document.documentElement.dataset.theme = 'dark'")
            assert page.locator("#document-dialog .commentary-guide-button").is_visible()
            page.evaluate("document.documentElement.dataset.theme = 'light'")

        ready(page, "comite-huelga-1917-encarcelado")
        page.get_by_role("button", name="Revelar personajes", exact=True).click()
        names = page.locator(".document-person-names").inner_text()
        assert all(name in names for name in ("Besteiro", "Largo Caballero", "Anguiano", "Saborit"))
        records = json.loads((ROOT / "data/documentos.json").read_text())
        group = next(group for group in records["textGroups"] if len(group) > 1)
        response = context.request.get(f"{BASE}/compartir/{group[1]}.html")
        html = response.text()
        assert response.ok
        assert f'assets/compartir/{group[0]}.jpg' in html
        assert 'property="og:image"' in html and 'content="1200"' in html
        page.goto(f"{BASE}/compartir/{group[1]}.html")
        page.wait_for_selector("#document-dialog[open]")
        assert page.url.endswith(f"#documento={group[0]}")

        page.goto(f"{BASE}/index.html")
        for year in range(1994, 2000):
            page.get_by_role("button", name=f"Abrir histórico de {year}", exact=True).click()
            page.locator(".archive-dialog-content").get_by_text("Espacio preparado para los exámenes de selectividad LOGSE.", exact=False).wait_for()
            assert "LOGSE" in page.locator(".archive-dialog-content").inner_text()
            assert page.locator(".archive-dialog-content li span").filter(has_text="Examen no localizado").count() == 6
            assert "huecos son orientativos" in page.locator(".archive-dialog-content").inner_text()
            assert page.locator(".archive-dialog-content li a").count() == 0
            page.locator(".archive-close").click()
        browser.close()
    print("Homework persistence, errors, cross-tab updates, materials and static sharing: OK")


if __name__ == "__main__":
    verify()
