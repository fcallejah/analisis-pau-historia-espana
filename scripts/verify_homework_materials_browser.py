"""Verify local homework, new materials and crawler-friendly document links."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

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


def embedded_font_names(reader):
    names = set()
    for page in reader.pages:
        fonts = page["/Resources"].get_object().get("/Font", {}).get_object()
        names.update(str(font.get_object().get("/BaseFont")) for font in fonts.values())
    return names


def verify():
    exam_pdf = ROOT / "assets/documentos/1995-1996-titular-ordinaria.pdf"
    pdf_reader = PdfReader(exam_pdf)
    pdf_text = " ".join(" ".join((page.extract_text() or "").split()) for page in pdf_reader.pages)
    pdf_fonts = embedded_font_names(pdf_reader)
    assert len(pdf_reader.pages) == 2
    assert pdf_text.count("UNIVERSIDADES DE ANDALUCÍA") == 2
    assert pdf_text.count("Aclaraciones previas") == 2
    assert "OPCIÓN A" in pdf_text and "OPCIÓN B" in pdf_text
    assert pdf_text.count("CURSO 1995–1996 · TITULAR ORDINARIA") == 2
    assert "RECONSTRUCCIÓN" not in pdf_text
    assert any("ArialNarrow" in font for font in pdf_fonts)
    assert any("TimesNewRoman" in font for font in pdf_fonts)
    assert not any("Georgia" in font or "ArialMT" in font for font in pdf_fonts)
    assert "BOE del 24-10-1939" in pdf_text
    assert "B.O.E." not in pdf_text
    assert "Ultimátum norteamericano a España" in pdf_text
    expected_prompts = (
        "¿Cómo se vivió desde España la Segunda Guerra Mundial?",
        "Establece un balance económico, social, político e ideológico de la Guerra Civil.",
        "Comenta la Ley de Reforma Agraria de la II República.",
        "La situación de España en el contexto de la crisis de 1898.",
        "¿Cómo transcurre en España el ciclo revolucionario de 1820?",
        "Explica los desequilibrios regionales en el desarrollo económico y social español.",
        "Presenta la incidencia del proceso de industrialización del siglo XX en Andalucía.",
        "Relaciona la Guerra de Cuba con la crisis ideológica que atraviesa España en 1898.",
        "¿Cómo se explica la intervención norteamericana en la guerra de Cuba?",
        "1917: la descomposición del sistema canovista.",
        "Comenta la dimensión interna e internacional de la guerra civil española.",
        "¿Qué son las Internacionales obreras y cómo se inserta el obrerismo español en el contexto de la I Internacional?",
        "Principales opciones políticas de la I República: liberales moderados y progresistas, los demócratas.",
        "Destaca los principales cambios socioeconómicos y culturales por los que ha atravesado España en la década de los ochenta de este siglo (siglo XX).",
    )
    assert all(prompt in pdf_text for prompt in expected_prompts)

    exam_2000 = PdfReader(ROOT / "assets/documentos/1999-2000-titular-ordinaria.pdf")
    exam_2000_text = " ".join(" ".join((page.extract_text() or "").split()) for page in exam_2000.pages)
    exam_2000_pages = [" ".join((page.extract_text() or "").split()) for page in exam_2000.pages]
    exam_2000_fonts = embedded_font_names(exam_2000)
    assert len(exam_2000_pages) == 3
    assert exam_2000_text.count("UNIVERSIDADES DE ANDALUCÍA") == 3
    assert "OPCIÓN A" in exam_2000_pages[0] and "Supresión de los señoríos jurisdiccionales" in exam_2000_pages[0]
    assert "OPCIÓN B" in exam_2000_pages[1] and "La oposición al franquismo" in exam_2000_pages[1]
    assert "CRITERIOS ESPECÍFICOS DE CORRECCIÓN" in exam_2000_pages[2]
    assert all(criterion in exam_2000_pages[2] for criterion in (
        "CONOCIMIENTO DE LOS HECHOS", "CALIDAD INTERPRETATIVA", "FORMA Y EXPRESIÓN",
    ))
    assert "RECONSTRUCCIÓN" not in exam_2000_text
    assert "contubernio" in exam_2000_text.casefold() and "la oposición al franquismo" in exam_2000_text.casefold()
    assert "El Congreso del Movimiento Europeo" in exam_2000_text and "Múnich" in exam_2000_text
    assert any("ArialNarrow" in font for font in exam_2000_fonts)
    assert any("TimesNewRoman" in font for font in exam_2000_fonts)
    assert not any("Georgia" in font or "ArialMT" in font for font in exam_2000_fonts)

    questions = json.loads((ROOT / "data/preguntas-cortas.json").read_text())
    historical = [question for question in questions if question["anio"] == 1996]
    assert len(historical) == 4
    expected_blocks = {
        "Relaciona la Guerra de Cuba con la crisis ideológica que atraviesa España en 1898.": 7,
        "¿Cómo se explica la intervención norteamericana en la guerra de Cuba?": 7,
        "Establece un balance económico, social, político e ideológico de la Guerra Civil.": 10,
        "¿Cómo se vivió desde España la Segunda Guerra Mundial?": 11,
    }
    assert {question["pregunta"]: question["bloque"] for question in historical} == expected_blocks
    assert all(question["convocatoria"] == "1996 · Titular ordinaria" for question in historical)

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
        for year in range(1994, 2001):
            page.get_by_role("button", name=f"Abrir histórico de {year}", exact=True).click()
            note = page.locator(".archive-dialog-content > p")
            note.get_by_text("El paso del COU", exact=False).wait_for()
            assert "solo los modelos LOGSE andaluces" in note.inner_text()
            assert note.evaluate(
                "node => node.previousElementSibling.matches('ul') && node.previousElementSibling.querySelectorAll('li').length === 6"
            )
            missing_count = 5 if year in (1996, 2000) else 6
            assert page.locator(".archive-dialog-content li span").filter(has_text="Examen no localizado").count() == missing_count
            assert page.locator(".archive-dialog-content li span").first.evaluate(
                "node => getComputedStyle(node).boxShadow !== 'none'"
            )
            note_text = page.locator(".archive-dialog-content").inner_text()
            if year == 2000:
                assert "huecos" not in note_text
            else:
                expected_huecos = "cinco huecos" if year == 1996 else "seis huecos"
                assert expected_huecos in note_text
            exam_links = page.locator(".archive-dialog-content > ul").nth(1).locator("a")
            if year in (1996, 2000):
                assert exam_links.count() == 1
                assert exam_links.first.inner_text() == "Titular ordinaria"
                pdf_url = exam_links.first.get_attribute("href")
                expected_pdf = (
                    "https://drive.google.com/file/d/1iYh19iGteOgmvEAqhmlzXXa9epmcn2wL/view?usp=drive_link"
                    if year == 1996 else
                    "https://drive.google.com/file/d/1b27-cU4BjM-vtIeIV7t580joxLrYZ_Ss/view?usp=drive_link"
                )
                assert pdf_url == expected_pdf
                assert exam_links.first.get_attribute("target") == "_blank"
                assert exam_links.first.get_attribute("rel") == "noopener noreferrer"
            else:
                assert page.locator(".archive-dialog-content li a").count() == 0
            if year < 1996:
                assert "se unificaron las pruebas de acceso a la universidad en Andalucía" in note.inner_text()
                assert note.locator("a").get_attribute("href") == "https://dialnet.unirioja.es/servlet/articulo?codigo=234674"
            else:
                assert "se unificaron las pruebas de acceso a la universidad en Andalucía" not in note.inner_text()
                assert note.locator("a").count() == 0
            page.locator(".archive-close").click()
        browser.close()
    print("Homework persistence, errors, cross-tab updates, materials and static sharing: OK")


if __name__ == "__main__":
    verify()
