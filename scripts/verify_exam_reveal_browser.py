"""Verify the simulator's generation animation and reduced-motion behavior."""
from playwright.sync_api import sync_playwright


URL = "http://localhost:8765/index.html"


def verify():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for motion in ("no-preference", "reduce"):
            page = browser.new_page(service_workers="block", reduced_motion=motion)
            page.goto(URL)
            page.wait_for_function("!document.querySelector('#exam-generate').disabled")
            page.locator("#exam-generate").click()
            paper = page.locator(".exam-paper")
            assert paper.evaluate("node => node.classList.contains('exam-paper-reveal')")
            pseudo = lambda: paper.evaluate("node => getComputedStyle(node, '::after').display")
            assert (pseudo() == "none") == (motion == "reduce")
            if motion == "no-preference":
                assert paper.evaluate("node => getComputedStyle(node, '::after').animationName") == "exam-reveal"
                page.wait_for_function("""() => {
                    const paper = document.querySelector('.exam-paper');
                    return paper.getAnimations({subtree: true}).some(animation =>
                        animation.animationName === 'exam-reveal' && animation.playState === 'finished');
                }""")
                assert paper.evaluate("node => getComputedStyle(node, '::after').clipPath") == "inset(100% 0px 0px)"
                page.emulate_media(media="print")
                assert pseudo() == "none"
                page.emulate_media(media="screen")
            page.reload()
            page.wait_for_function("!document.querySelector('#exam-generate').disabled")
            assert not page.locator(".exam-paper").evaluate("node => node.classList.contains('exam-paper-reveal')")
            page.locator("#exam-generate").click()
            page.get_by_role("button", name="Sí, generar otro").click()
            assert page.locator(".exam-paper-reveal").count() == 1
            page.close()
        browser.close()
    print("Revelación del simulacro y movimiento reducido: OK")


if __name__ == "__main__":
    verify()
