from base64 import b64encode
from io import BytesIO
import os
from pathlib import Path
import subprocess
import tempfile

from pypdf import PdfReader
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/documentos/1995-1996-titular-ordinaria.pdf"
REFERENCE = ROOT / "assets/documentos/1999-2000-titular-ordinaria.pdf"

HTML = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><style>
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; width: 595.28pt; height: 841.89pt; }
body { position: relative; color: #000; background: #fff; font: 11pt/1.16 "Arial Narrow", Arial, sans-serif; }
.option-a, .option-b { position: absolute; inset: 0; }
.exam-header { position: absolute; top: 47.5pt; left: 52.5pt; width: 508.2pt; height: 57.2pt; border: .65pt solid #222; border-collapse: collapse; table-layout: fixed; }
.exam-header td { padding: 0 6pt; vertical-align: middle; border: 0; }
.logo-cell { width: 82pt; padding: 0 !important; vertical-align: top !important; }
.logo-cell img { display: block; position: relative; top: 6pt; left: 10pt; width: 39pt; height: 45pt; object-fit: contain; }
.institution { width: 332pt; text-align: center; vertical-align: top !important; padding-top: 2pt !important; font: bold 12pt/1.35 "Times New Roman", Times, serif; }
.course { display: block; margin-top: 2pt; font: bold 7pt/1.1 "Arial Narrow", Arial, sans-serif; }
.exam-type { width: 94pt; text-align: center; vertical-align: top !important; padding-top: 3pt !important; font: bold 10pt/1.15 "Arial Narrow", Arial, sans-serif; }
.exam-type span { display: block; margin-top: 11pt; }
.instructions { position: absolute; top: 118pt; left: 52.5pt; width: 508.2pt; height: 88.5pt; border: .8pt solid #000; border-collapse: collapse; margin: 0; font: bold 8.5pt/1.08 "Arial Narrow", Arial, sans-serif; }
.instructions th { width: 82pt; border-right: .8pt solid #000; padding: 2pt; text-align: center; vertical-align: top; font-size: 9pt; }
.instructions td { padding: 2pt 8pt; vertical-align: top; }
.instructions ol { margin: 0; padding-left: 12pt; }
.instructions li { margin: 0; padding-left: 0; }
.exam-content { position: absolute; top: 218.4pt; left: 84pt; width: 427pt; }
.option-title { margin: 0 0 12pt; font-weight: 700; font-size: 11pt; }
.section-title { margin: 8pt 0 6pt; font-weight: 700; }
.document { margin: 0 0 5pt; }
.document p { margin: 0 0 10pt; text-align: justify; }
.source { margin: 8pt 0 10pt; text-align: right; font-size: 9pt; }
.questions { margin: 0 0 8pt; padding-left: 28pt; }
.questions li { margin: 5pt 0; padding-left: 0; }
.repertory-title { margin-top: 8pt; }
</style></head><body>
<section class="option-a">
<table class="exam-header"><tr><td class="logo-cell"><img src="__LOGO__" alt=""></td><td class="institution">UNIVERSIDADES DE ANDALUCÍA<br>PRUEBA DE ACCESO A LA UNIVERSIDAD<span class="course">CURSO 1995–1996 · TITULAR ORDINARIA</span></td><td class="exam-type">BACHILLERATO<span>COMPOSICIÓN DE<br>TEXTO HISTÓRICO</span></td></tr></table>
<table class="instructions"><tr><th>Aclaraciones<br>previas:</th><td><ol>
<li>Recuerde que el ejercicio tiene dos opciones (A y B) y que deberá elegir una de las dos.</li>
<li>Cada opción tiene dos posibilidades: un comentario de texto y dos cuestiones, y un repertorio de cinco preguntas.</li>
<li>Dentro de la opción elegida, deberá escoger una de las dos posibilidades: el comentario de texto y las dos preguntas, o el repertorio de cinco preguntas.</li>
<li>La calificación de la prueba será la siguiente: si ha escogido el comentario de texto y las dos preguntas, la puntuación será de 6 puntos como máximo para el texto y 2 puntos como máximo para cada una de las preguntas. Si se ha escogido el repertorio, la puntuación será de 2 puntos como máximo por cada pregunta.</li>
</ol></td></tr></table>
<main class="exam-content"><p class="option-title">OPCIÓN A:</p>
<p class="section-title">Texto:</p>
<div class="document">
<p>Con motivo de la gloriosa Cruzada en que España tuvo que superar la crisis más grave de su historia, se puso de relieve la capital importancia que para la vida de la Nación tiene el contar en territorio patrio con las industrias necesarias para la guerra y las primeras materias primas indispensables para la vida.</p>
<p>La situación de nuestra economía exige, por otra parte, esfuerzos considerables para redimir a España de la importación de productos exóticos, capaces de producirse o manufacturarse en el área de nuestra nación [...]</p>
<p>En su virtud, DISPONGO:</p>
<p>Art. 1.º Cuando las necesidades de la defensa o de la economía nacionales aconsejen el establecimiento en España de una industria y se haga preciso estimular la iniciativa particular para su implantación, podrá ser declarada, previos los informes técnicos y económicos correspondientes, de interés nacional. [...]</p>
</div>
<p class="source"><em>BOE</em> del 24-10-1939.</p>
<p class="section-title">Cuestiones:</p>
<ol class="questions"><li>¿Cómo se vivió desde España la Segunda Guerra Mundial?</li><li>Establece un balance económico, social, político e ideológico de la Guerra Civil.</li></ol>
<p class="section-title repertory-title">Repertorio de preguntas:</p>
<ol class="questions">
<li>Comenta la Ley de Reforma Agraria de la II República.</li>
<li>La situación de España en el contexto de la crisis de 1898.</li>
<li>¿Cómo transcurre en España el ciclo revolucionario de 1820?</li>
<li>Explica los desequilibrios regionales en el desarrollo económico y social español.</li>
<li>Presenta la incidencia del proceso de industrialización del siglo XX en Andalucía.</li>
</ol></main>
</section>
<section class="option-b">
<table class="exam-header"><tr><td class="logo-cell"><img src="__LOGO__" alt=""></td><td class="institution">UNIVERSIDADES DE ANDALUCÍA<br>PRUEBA DE ACCESO A LA UNIVERSIDAD<span class="course">CURSO 1995–1996 · TITULAR ORDINARIA</span></td><td class="exam-type">BACHILLERATO<span>COMPOSICIÓN DE<br>TEXTO HISTÓRICO</span></td></tr></table>
<table class="instructions"><tr><th>Aclaraciones<br>previas:</th><td><ol>
<li>Recuerde que el ejercicio tiene dos opciones (A y B) y que deberá elegir una de las dos.</li>
<li>Cada opción tiene dos posibilidades: un comentario de texto y dos cuestiones, y un repertorio de cinco preguntas.</li>
<li>Dentro de la opción elegida, deberá escoger una de las dos posibilidades: el comentario de texto y las dos preguntas, o el repertorio de cinco preguntas.</li>
<li>La calificación de la prueba será la siguiente: si ha escogido el comentario de texto y las dos preguntas, la puntuación será de 6 puntos como máximo para el texto y 2 puntos como máximo para cada una de las preguntas. Si se ha escogido el repertorio, la puntuación será de 2 puntos como máximo por cada pregunta.</li>
</ol></td></tr></table>
<main class="exam-content"><p class="option-title">OPCIÓN B:</p>
<p class="section-title">Texto:</p>
<div class="document">
<p>Considerando que las horribles condiciones que han existido en la isla de Cuba, tan próxima a nuestras costas, por más de tres años, condiciones que han ofendido el sentido moral del pueblo de los Estados Unidos durante una visita amistosa al puerto de La Habana [...] no pueden soportarse por más tiempo, como lo afirma el presidente de los Estados Unidos en su mensaje de 11 de abril de 1898, sobre el cual el Congreso ha sido invitado a pronunciarse.</p>
<p>En consecuencia, el Senado y la Cámara de Representantes de los Estados Unidos, reunidos en Congreso han resuelto:</p>
<p>Primero: que el pueblo de la isla de Cuba es, y tiene derecho a ser, libre e independiente.</p>
<p>Segundo: que los Estados Unidos tienen el deber de pedir, y por tanto el gobierno de los Estados Unidos pide, que el gobierno español renuncie inmediatamente a su autoridad y gobierno sobre la isla de Cuba y retire de Cuba y de las aguas cubanas sus fuerzas terrestres y navales [...].</p>
</div>
<p class="source">La guerra de Cuba. <em>Ultimátum norteamericano a España</em>. 19 de abril de 1898.</p>
<p class="section-title">Cuestiones:</p>
<ol class="questions"><li>Relaciona la Guerra de Cuba con la crisis ideológica que atraviesa España en 1898.</li><li>¿Cómo se explica la intervención norteamericana en la guerra de Cuba?</li></ol>
<p class="section-title repertory-title">Repertorio de preguntas:</p>
<ol class="questions">
<li>1917: la descomposición del sistema canovista.</li>
<li>Comenta la dimensión interna e internacional de la guerra civil española.</li>
<li>¿Qué son las Internacionales obreras y cómo se inserta el obrerismo español en el contexto de la I Internacional?</li>
<li>Principales opciones políticas de la I República: liberales moderados y progresistas, los demócratas.</li>
<li>Destaca los principales cambios socioeconómicos y culturales por los que ha atravesado España en la década de los ochenta de este siglo (siglo XX).</li>
</ol></main>
</section>
</body></html>"""


def page_html(option):
    start = HTML.index("<body>")
    section_start = HTML.index(f'<section class="{option}">', start)
    section_end = HTML.index("</section>", section_start) + len("</section>")
    return HTML[:start + len("<body>")] + HTML[section_start:section_end] + "</body></html>"


def logo_data_uri():
    image = PdfReader(REFERENCE).pages[0].images[0].image.crop((378, 54, 617, 326))
    output = BytesIO()
    image.save(output, format="PNG")
    return f"data:image/png;base64,{b64encode(output.getvalue()).decode('ascii')}"


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".reconstruir-1996-", dir=ROOT) as temporary_directory:
        page_paths = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                args=["--disable-gpu"], env={**os.environ, "TMPDIR": temporary_directory}
            )
            page = browser.new_page()
            logo = logo_data_uri()
            for option in ("option-a", "option-b"):
                page.set_content(page_html(option).replace("__LOGO__", logo), wait_until="load")
                overflow = page.evaluate("""() => {
                    const box = document.querySelector('.instructions').getBoundingClientRect();
                    const instructions = document.querySelector('.instructions ol').getBoundingClientRect();
                    const content = document.querySelector('.exam-content').getBoundingClientRect();
                    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                    let node;
                    while ((node = walker.nextNode())) {
                        if (!node.textContent.trim()) continue;
                        const range = document.createRange();
                        range.selectNodeContents(node);
                        for (const rect of range.getClientRects()) {
                            if (rect.left < 0 || rect.top < 0 ||
                                rect.right > 595.28 * 4 / 3 ||
                                rect.bottom > 841.89 * 4 / 3) return true;
                        }
                    }
                    return instructions.bottom > box.bottom || content.top < box.bottom ||
                           content.bottom > 841.89 * 4 / 3;
                }""")
                if overflow:
                    raise ValueError(f"{option} se desborda de la página o del recuadro de instrucciones.")
                page_path = Path(temporary_directory) / f"{option}.pdf"
                page.pdf(path=str(page_path), format="A4", print_background=True, prefer_css_page_size=True)
                if len(PdfReader(page_path).pages) != 1:
                    raise ValueError(f"{option} debe ocupar exactamente una página.")
                page_paths.append(str(page_path))
            browser.close()
        subprocess.run(
            ["swift", str(ROOT / "scripts/combinar-paginas-pdf.swift"), str(OUTPUT), *page_paths],
            check=True,
            env={**os.environ, "TMPDIR": temporary_directory},
        )


if __name__ == "__main__":
    main()
