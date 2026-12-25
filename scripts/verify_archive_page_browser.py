"""Verify the standalone archive and its course completeness indicators."""
from playwright.sync_api import sync_playwright


BASE = "http://127.0.0.1:8765"


def check_mouse_drag(engine):
    browser = engine.launch()
    context = browser.new_context(viewport={"width": 375, "height": 812}, service_workers="block")
    context.route("https://**", lambda route: route.abort())
    page = context.new_page()
    page.goto(f"{BASE}/almacen-examenes.html")
    page.locator("#archivo-orientaciones").wait_for()
    track = page.locator(".archive-quick-links")
    track.scroll_into_view_if_needed()
    page.wait_for_function("""() => {
        const track = document.querySelector('.archive-quick-links');
        return Math.abs(track.children[1].getBoundingClientRect().left - track.getBoundingClientRect().left) < 2;
    }""")
    box = track.bounding_box()
    y = box["y"] + box["height"] / 2
    right, left = box["x"] + box["width"] * .8, box["x"] + box["width"] * .18

    def drag(start, end):
        page.mouse.move(start, y)
        page.mouse.down()
        page.mouse.move(end, y, steps=12)
        page.mouse.up()

    track.evaluate("""node => {
        window.archiveDragTrace = [];
        node.addEventListener('pointerup', () => {
            const start = performance.now();
            window.archiveDragStart = node.scrollLeft;
            function frame(now) {
                window.archiveDragTrace.push(node.scrollLeft);
                if (now - start < 450) requestAnimationFrame(frame);
                else window.archiveDragTraceDone = true;
            }
            requestAnimationFrame(frame);
        }, {once: true});
    }""")
    drag(right, left)
    page.wait_for_function(
        "document.querySelectorAll('.archive-quick-dot')[1].getAttribute('aria-current') === 'true'"
    )
    page.wait_for_function("window.archiveDragTraceDone === true")
    trace = page.evaluate("window.archiveDragTrace")
    assert abs(trace[0] - page.evaluate("window.archiveDragStart")) < 40
    assert len(set(trace)) >= 4
    assert page.url == f"{BASE}/almacen-examenes.html"
    drag(left, right)
    page.wait_for_function(
        "document.querySelectorAll('.archive-quick-dot')[0].getAttribute('aria-current') === 'true'"
    )
    page.wait_for_timeout(500)
    drag(left, right)
    page.wait_for_function(
        "document.querySelectorAll('.archive-quick-dot')[2].getAttribute('aria-current') === 'true'"
    )
    page.wait_for_function("""() => {
        const track = document.querySelector('.archive-quick-links');
        return Math.abs(track.children[3].getBoundingClientRect().left - track.getBoundingClientRect().left) < 2;
    }""")
    assert page.url == f"{BASE}/almacen-examenes.html"
    page.get_by_role("link", name="Banco de documentos PAU").click()
    page.wait_for_url(f"{BASE}/documentos.html")
    context.close()
    browser.close()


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
            if path == "almacen-examenes.html":
                assert page.get_by_text("Explora más recursos", exact=True).count() == 0
                assert page.get_by_text("Créditos de la imagen", exact=True).count() == 0
                assert page.locator(".archive-quick-link:not([aria-hidden=true])").count() == 3
            heading_link = page.locator("#archivo-orientaciones-title a")
            heading_link.wait_for()
            assert heading_link.get_attribute("href") == "almacen-examenes.html"
            assert heading_link.locator(".ext-icon[aria-hidden=true] path").count() == 1
            assert heading_link.inner_text() == (
                "Almacén de exámenes · Historia de España · Desde 1994 hasta 2026"
            )
            assert page.locator("#archivo-orientaciones-title").inner_text() == (
                "Almacén de exámenes · Historia de España · Desde 1994 hasta 2026"
            )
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
                if year == 2015:
                    assert lists.nth(1).locator("a").all_text_contents() == [
                        *(f"Modelo {number}" for number in range(1, 7)),
                    ]
                if year == 1994:
                    assert lists.nth(1).locator("a").all_text_contents() == [
                        *(f"Modelo {number}" for number in range(1, 7)),
                    ]
                    assert "fecha pendiente de cotejo" in dialog.inner_text()
                    assert dialog.get_by_role("link", name="Academia Vélez", exact=True).get_attribute(
                        "href"
                    ) == "https://academiavelez.xyz/select_historia.php"
                if year == 1996:
                    link = lists.nth(1).get_by_role("link", name="Titular ordinaria · reconstruido")
                    assert link.get_attribute("href") == "https://drive.google.com/file/d/1LD_rqdIKvrJcGrW-OLUyFciTSTuIDAGi/view"
                    assert "no es un facsímil original" in dialog.inner_text()
                available = orientation + exams
                total = max(6, exams) + 1
                assert button.get_attribute("aria-description") == (
                    f"{status} · {available} de {total} archivos localizados"
                ), (path, year, status)
                assert ("archive-complete" in (button.get_attribute("class") or "")) == (status == "Curso completo")
                assert ("archive-no-material" in (button.get_attribute("class") or "")) == (status == "Sin material localizado")
                assert ("archive-partial" in (button.get_attribute("class") or "")) == (0 < available < total)
                fraction = button.evaluate("node => parseFloat(node.style.getPropertyValue('--archive-completion'))")
                assert abs(fraction - 100 * available / total) < .001
                if 0 < available < total:
                    background = button.evaluate("node => getComputedStyle(node).backgroundImage")
                    assert "linear-gradient" in background and "rgb(120, 147, 38)" in background
                    assert "rgb(232, 244, 189)" in background
                    assert "rgb(241, 243, 234)" in background
                    assert " - 0.5px" in background and " + 0.5px" in background
                    assert button.evaluate("node => getComputedStyle(node).borderTopWidth") == "1px"
                elif available == total:
                    assert button.evaluate("node => getComputedStyle(node).backgroundColor") == "rgb(201, 231, 139)"
                page.keyboard.press("Escape")
            for width in (320, 768, 1280):
                page.set_viewport_size({"width": width, "height": 900})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
        page.goto(f"{BASE}/index.html")
        page.get_by_role("link", name="EXÁMENES Y DIRECTRICES · PDF Almacén de exámenes").click()
        page.wait_for_url("**/almacen-examenes.html")
        assert page.locator("#archivo-orientaciones").is_visible()
        license_link = page.get_by_role("link", name="Licencias", exact=True)
        assert license_link.get_attribute("href") == "licencias-almacen.html"
        license_page = context.new_page()
        license_page.goto(f"{BASE}/{license_link.get_attribute('href')}")
        assert license_page.get_by_role("link", name="Noulas / Wikimedia Commons").is_visible()
        assert license_page.get_by_role("link", name="CC BY-SA 3.0").is_visible()
        license_page.close()
        carousel = page.get_by_role("region", name="Otros recursos de Historia de España")
        quick_links = carousel.get_by_role("navigation", name="Recursos destacados")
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
        page.set_viewport_size({"width": 375, "height": 812})
        assert quick_links.evaluate("node => getComputedStyle(node).display") == "flex"
        assert quick_links.evaluate("node => node.scrollWidth > node.clientWidth")
        assert carousel.locator(".archive-quick-dot").count() == 3
        cards_box = quick_links.bounding_box()
        controls_box = carousel.locator(".archive-quick-controls").bounding_box()
        archive_box = page.locator("#archivo-orientaciones").bounding_box()
        assert abs((controls_box["y"] - cards_box["y"] - cards_box["height"]) -
                   (archive_box["y"] - controls_box["y"] - controls_box["height"])) < 1
        course_cards = page.locator(
            "#archivo-orientaciones .orientation-current, #archivo-orientaciones .orientation-courses > li > *"
        )
        original_years = course_cards.all_text_contents()
        assert original_years[0].endswith("2027") and original_years[-1].startswith("1994")
        assert page.locator("#archivo-orientaciones .orientation-courses").evaluate(
            "node => getComputedStyle(node).display"
        ) == "grid"
        assert course_cards.count() == 34
        assert carousel.locator(".archive-quick-nav, .archive-quick-toggle").count() == 0
        carousel.locator(".archive-quick-dot").nth(0).click()
        assert carousel.locator(".archive-quick-controls").get_attribute("data-paused") == "true"
        assert "Reanudar rotación" in carousel.locator(".archive-quick-dot").nth(0).get_attribute("aria-label")
        carousel.locator(".archive-quick-dot").nth(1).click()
        page.wait_for_function(
            "document.querySelectorAll('.archive-quick-dot')[1].getAttribute('aria-current') === 'true'"
        )
        carousel.locator(".archive-quick-dot").nth(2).click()
        page.wait_for_function(
            "document.querySelectorAll('.archive-quick-dot')[2].getAttribute('aria-current') === 'true'"
        )
        quick_links.evaluate("""node => {
            const copy = node.children[node.children.length - 1];
            node.scrollTo({left: copy.getBoundingClientRect().left - node.getBoundingClientRect().left
              + node.scrollLeft - node.clientLeft, behavior: 'instant'});
        }""")
        page.wait_for_function(
            "document.querySelector('.archive-quick-dot[aria-current=true]') === document.querySelectorAll('.archive-quick-dot')[0]"
        )
        page.wait_for_function(
            """(() => {
              const track = document.querySelector('.archive-quick-links');
              const first = track.children[1];
              return Math.abs(first.getBoundingClientRect().left - track.getBoundingClientRect().left) < 2;
            })()"""
        )
        quick_links.evaluate("""node => {
            const copy = node.children[0];
            node.scrollTo({left: copy.getBoundingClientRect().left - node.getBoundingClientRect().left
              + node.scrollLeft - node.clientLeft, behavior: 'instant'});
        }""")
        page.wait_for_function(
            "document.querySelector('.archive-quick-dot[aria-current=true]') === document.querySelectorAll('.archive-quick-dot')[2]"
        )
        page.wait_for_function(
            """(() => {
              const track = document.querySelector('.archive-quick-links');
              const last = track.children[3];
              return Math.abs(last.getBoundingClientRect().left - track.getBoundingClientRect().left) < 2;
            })()"""
        )
        assert course_cards.all_text_contents() == original_years
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function(
            "document.querySelector('.archive-quick-dot[aria-current=true]').getAttribute('aria-label').includes('movimiento reducido activado')"
        )
        assert "movimiento reducido activado" in carousel.locator(
            ".archive-quick-dot[aria-current=true]"
        ).get_attribute("aria-label")
        assert carousel.locator(".archive-quick-controls").get_attribute("data-paused") == "true"
        page.emulate_media(reduced_motion="no-preference")
        for label, destination in (
            ("Generador de exámenes", "/index.html#generador-examen"),
            ("Apuntes y temario", "/index.html#apuntes"),
            ("Banco de documentos PAU", "/documentos.html"),
        ):
            page.goto(f"{BASE}/almacen-examenes.html")
            page.get_by_role("region", name="Otros recursos de Historia de España").get_by_role(
                "navigation", name="Recursos destacados"
            ).get_by_role("link", name=label).click()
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
        assert failed_page.get_by_role("button", name="Abrir histórico de 2025").get_attribute("aria-description") == "Curso completo · 7 de 7 archivos localizados"
        assert failed_page.locator(".archive-coverage").inner_text() == "30 de 34 cursos con material"
        failing.close()
        context.close()

        touch_context = browser.new_context(
            viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True,
            service_workers="block",
        )
        touch_context.route("https://**", lambda route: route.abort())
        touch_page = touch_context.new_page()
        touch_page.goto(f"{BASE}/almacen-examenes.html")
        touch_page.locator("#archivo-orientaciones").wait_for()
        touch_track = touch_page.locator(".archive-quick-links")
        touch_track.scroll_into_view_if_needed()
        touch_page.wait_for_function(
            "document.querySelector('.archive-quick-controls').dataset.paused === 'false'"
        )
        touch_page.wait_for_function(
            "parseFloat(document.querySelector('.archive-quick-dots').style.getPropertyValue('--archive-progress')) > .02"
        )
        fill = touch_page.locator(".archive-quick-dot[aria-current=true] span")
        initial_width = fill.evaluate("node => parseFloat(getComputedStyle(node, '::after').width)")
        touch_page.wait_for_function(
            "parseFloat(document.querySelector('.archive-quick-dots').style.getPropertyValue('--archive-progress')) > .13"
        )
        assert fill.evaluate("node => parseFloat(getComputedStyle(node, '::after').width)") > initial_width + 1
        box = touch_track.bounding_box()
        x, y = box["x"] + box["width"] * .8, box["y"] + box["height"] / 2
        cdp = touch_context.new_cdp_session(touch_page)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        touch_page.wait_for_function(
            "document.querySelector('.archive-quick-controls').dataset.paused === 'true'"
        )
        frozen = touch_page.locator(".archive-quick-dots").evaluate(
            "node => parseFloat(node.style.getPropertyValue('--archive-progress'))"
        )
        touch_page.wait_for_timeout(6800)
        assert abs(touch_page.locator(".archive-quick-dots").evaluate(
            "node => parseFloat(node.style.getPropertyValue('--archive-progress'))"
        ) - frozen) < 0.001
        assert touch_page.locator(".archive-quick-dot").nth(0).get_attribute("aria-current") == "true"
        for offset in (30, 65, 110, 155, 200, 245):
            cdp.send("Input.dispatchTouchEvent", {
                "type": "touchMove", "touchPoints": [{"x": x - offset, "y": y}],
            })
            touch_page.wait_for_timeout(30)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        touch_page.wait_for_function(
            "document.querySelectorAll('.archive-quick-dot')[1].getAttribute('aria-current') === 'true'"
        )
        touch_page.wait_for_function(
            "document.querySelector('.archive-quick-controls').dataset.paused === 'false'"
        )
        touch_page.wait_for_function(
            "parseFloat(document.querySelector('.archive-quick-dots').style.getPropertyValue('--archive-progress')) > .45",
            timeout=7000,
        )
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []})
        touch_page.wait_for_function(
            "document.querySelector('.archive-quick-controls').dataset.paused === 'false'"
        )
        assert touch_page.locator(".archive-quick-dots").evaluate(
            "node => parseFloat(node.style.getPropertyValue('--archive-progress'))"
        ) < .05
        touch_page.wait_for_timeout(3000)
        assert touch_page.locator(".archive-quick-dot").nth(1).get_attribute("aria-current") == "true"
        active_dot = touch_page.locator(".archive-quick-dot[aria-current=true]")
        active_dot.tap()
        assert "Reanudar rotación" in active_dot.get_attribute("aria-label")
        touch_page.evaluate("document.activeElement.blur()")
        assert touch_page.locator(".archive-quick-controls").get_attribute("data-paused") == "true"
        active_dot.tap()
        assert "Pausar rotación" in active_dot.get_attribute("aria-label")
        touch_page.evaluate("document.activeElement.blur()")
        touch_page.wait_for_function(
            "document.querySelector('.archive-quick-controls').dataset.paused === 'false'"
        )
        touch_page.wait_for_function(
            "document.querySelectorAll('.archive-quick-dot')[2].getAttribute('aria-current') === 'true'",
            timeout=9000,
        )
        touch_context.close()
        browser.close()
        for engine in (playwright.chromium, playwright.webkit):
            check_mouse_drag(engine)
    print("OK: ruta, navegación, estados y errores del almacén.")


if __name__ == "__main__":
    run()
