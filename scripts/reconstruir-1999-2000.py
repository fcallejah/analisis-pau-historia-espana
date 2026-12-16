from base64 import b64encode
from io import BytesIO
from pathlib import Path
import subprocess
import tempfile

from pypdf import PdfReader
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/documentos/1999-2000-titular-ordinaria.pdf"
REFERENCE = ROOT / "assets/documentos/2000-2001-examen-1.pdf"

PAGE = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><style>
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; width: 595.28pt; height: 841.89pt; }
body { position: relative; color: #111; background: #fff; font-family: "Arial Narrow", Arial, sans-serif; }
.exam-header {
  position: absolute; top: 47.5pt; left: 52.5pt; width: 508.2pt; height: 57.2pt;
  border: .65pt solid #222; display: grid; grid-template-columns: 82pt 1fr 94pt;
  align-items: center;
}
.logo { position: absolute; left: 6pt; top: 2pt; width: 45.4pt; height: 49pt; }
.institution {
  grid-column: 2; align-self: start; margin-top: 1.2pt; text-align: center;
}
.institution-main { display: block; font: bold 12pt/1.35 "Times New Roman", Times, serif; }
.course { display: block; margin-top: 3pt; font: bold 8pt/1.1 "Arial Narrow", Arial, sans-serif; }
.exam-type {
  grid-column: 3; align-self: start; margin-top: 3pt; text-align: center;
  font: bold 10pt/1.15 "Arial Narrow", Arial, sans-serif;
}
.exam-level { display: block; margin-bottom: 10.5pt; }
.exam-program { display: block; line-height: 1.15; }
.instructions {
  position: absolute; top: 119pt; left: 52.5pt; width: 508.2pt; height: 88.5pt;
  border: .65pt solid #222; display: grid; grid-template-columns: 82pt 1fr;
  font: bold 9.2pt/1.1 "Arial Narrow", Arial, sans-serif;
}
.instructions-label {
  border-right: .65pt solid #222; padding: 0 4pt;
  text-align: center; font: bold 10pt/1.15 "Arial Narrow", Arial, sans-serif;
}
.instructions-copy { padding: 2pt 10pt 0; }
.instructions-copy p { margin: 0 0 1.5pt; }
.exam-content {
  position: absolute; top: 218.4pt; left: 84pt; width: 427pt;
  font: 11pt/1.23 "Arial Narrow", Arial, sans-serif;
}
.document-number { margin: 0 0 10pt; font-weight: 700; }
.prompt { margin: 0 0 11pt; }
.document-heading { margin: 0 0 8pt; font-weight: 700; }
.document-text p { margin: 0 0 8pt; text-align: justify; }
.clauses { width: 100%; margin: 2pt 0 7pt; border-collapse: collapse; }
.clauses td { vertical-align: top; padding: 0 0 7pt; }
.clauses .number { width: 28pt; padding-right: 4pt; }
.clauses .text { text-align: justify; }
.ellipsis { margin: 0 0 7pt; }
.source { margin: 8pt 0 0; text-align: right; font: italic 10pt/1.2 "Arial Narrow", Arial, sans-serif; }
</style></head><body>
<header class="exam-header">
  <img class="logo" src="__LOGO__" alt="">
  <div class="institution"><span class="institution-main">UNIVERSIDADES DE ANDALUCÍA<br>PRUEBA DE ACCESO A LA UNIVERSIDAD</span><span class="course">CURSO 1999–2000 · TITULAR ORDINARIA</span></div>
  <div class="exam-type"><span class="exam-level">BACHILLERATO</span><span class="exam-program">COMPOSICIÓN DE<br>TEXTO HISTÓRICO</span></div>
</header>
<section class="instructions">
  <div class="instructions-label">ACLARACIONES<br>PREVIAS</div>
  <div class="instructions-copy">__INSTRUCTIONS__</div>
</section>
<main class="exam-content">__CONTENT__</main>
</body></html>"""

INSTRUCTIONS = """<p>a) Duración: 1 hora y 30 minutos.</p>
<p>b) La prueba consiste en el desarrollo o elaboración de un tema histórico, relacionado con la información proporcionada en <strong>UNO</strong> de los documentos que se le presenta. En dicha composición deberá integrarse, por tanto, los conocimientos sobre la cuestión o el tema de que se trata y la información facilitada en el documento.</p>
<p>c) La prueba se valorará de 0 a 10 puntos, atendiendo a los siguientes criterios: 1) el conocimiento de los hechos, que se valorará entre 0 y 4 puntos; 2) la calidad interpretativa, entre 0 y 4 puntos; y 3) la forma y expresión, entre 0 y 2 puntos.</p>"""

DOCUMENTS = (
    """<p class="document-number">DOCUMENTO 1</p>
<p class="prompt">Componga un texto sobre el tema histórico al que se refiere el documento siguiente: <strong>Supresión de los señoríos jurisdiccionales.</strong></p>
<div class="document-text">
<p>“Incorporacion de los señoríos jurisdiccionales a la Nación: los territorios quedarán como propiedades particulares: abolición de los privilegios exclusivos, privativos; modo de reintegrar a los que obtengan estas prerrogativas por título oneroso o por recompensa de grandes servicios; nadie llamarse Señor de vasallos, ni ejercer jurisdicción.”</p>
<p>Deseando las Cortes generales y extraordinarias, remover los obstáculos que hayan podido oponerse al buen régimen, aumento de la población y prosperidad de la Monarquía española, decretan:</p>
<table class="clauses"><tr><td class="number">Iº.-</td><td class="text">Desde ahora quedan incorporados a la Nación todos los señoríos jurisdiccionales de cualquier clase y condición que sean.</td></tr>
<tr><td class="number">IIº.-</td><td class="text">Los corregidores, alcaldes mayores y demás empleados comprendidos en el artículo anterior cesarán desde la publicación de este decreto, a extensión de los ayuntamientos y alcaldes ordinarios que permanecerán hasta fin del presente año.</td></tr></table>
<p class="ellipsis">[...]</p>
<table class="clauses"><tr><td class="number">IVº.-</td><td class="text">Quedan abolidos los dictados de vasallo y vasallaje, y las prestaciones así reales como personales, que deban su origen a título jurisdiccional, a excepción de las que procedan de contrato libre en uso del sagrado derecho de la propiedad.</td></tr>
<tr><td class="number">Vº.-</td><td class="text">Los señoríos territoriales y sola riegos quedan desde ahora en la clase de los demás derechos de propiedad particular si no son de aquellos que por su naturaleza deban incorporarse a la Nación o de los que no se hayan cumplido las condiciones con las que se concedieron, de lo que resultará de los títulos de adquisición</td></tr></table>
</div>
<p class="source">Decreto LXXXII y del 6 de agosto de 1811.</p>""",
    """<p class="document-number">DOCUMENTO 2</p>
<p class="prompt">Componga un texto sobre el tema histórico al que se refiere el documento: <strong>La oposición al franquismo.</strong></p>
<div class="document-text">
<p class="document-heading">El «Contubernio» de Múnich.</p>
<p>El Congreso del Movimiento Europeo reunido en Múnich los días 7 y 8 de junio de 1962, estima que la integración, ya en forma de adhesión, ya de asociación, de todo país a Europa, exige de cada uno de ellos instituciones democráticas, lo que significa en el caso de España, de acuerdo con la Convención Europea de Derechos del Hombre y la Carta Social europea, lo siguiente:</p>
<table class="clauses"><tr><td class="number">1.º</td><td class="text">La instauración de instituciones auténticamente representativas y democráticas que garanticen que el gobierno se basa en el consentimiento de los gobernados.</td></tr>
<tr><td class="number">2.°</td><td class="text">La efectiva garantía de todos los derechos de la persona humana, en especial los de la libertad personal y de expresión, con supresión de la censura gubernativa.</td></tr>
<tr><td class="number">3.°</td><td class="text">El reconocimiento de la personalidad de las distintas comunidades naturales.</td></tr>
<tr><td class="number">4.°</td><td class="text">El ejercicio de las libertades sindicales sobre bases democráticas y de la defensa de los trabajadores, de sus derechos fundamentales, entre otros medios, por el de huelga.</td></tr>
<tr><td class="number">5.º</td><td class="text">La posibilidad de organización de corrientes de opinión y de partidos políticos con el reconocimiento de los derechos de la oposición.</td></tr></table>
<p>El Congreso tiene la fundada esperanza de que la evolución con arreglo a las anteriores bases permitirá la incorporación de España a Europa, de la que es un elemento esencial; y toma nota de que todos los delegados españoles presentes en el Congreso, expresan su firme convencimiento de que la mayoría de los delegados españoles desean que esa evolución se lleve a cabo de acuerdo con las normas de la prudencia política, con el ritmo más rápido que las circunstancias permitan, con sinceridad por parte de todos y con el compromiso de renunciar a toda violencia activa o pasiva antes, durante y después del proceso evolutivo</p>
</div>
<p class="source">Acuerdo político del Congreso de Múnich (República Federal Alemana), 8 de junio de 1962.</p>""",
)


def logo_data_uri():
    image = next(
        image.image
        for image in PdfReader(REFERENCE).pages[0].images
        if image.name == "X4.png"
    ).crop((360, 35, 630, 330))
    output = BytesIO()
    image.save(output, format="PNG")
    return f"data:image/png;base64,{b64encode(output.getvalue()).decode('ascii')}"


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary_directory:
        page_paths = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=["--disable-gpu"])
            page = browser.new_page()
            logo = logo_data_uri()
            for index, content in enumerate(DOCUMENTS, start=1):
                html = PAGE.replace("__LOGO__", logo)
                html = html.replace("__INSTRUCTIONS__", INSTRUCTIONS).replace("__CONTENT__", content)
                page.set_content(html, wait_until="load")
                page_path = Path(temporary_directory) / f"documento-{index}.pdf"
                page.pdf(path=str(page_path), format="A4", print_background=True, prefer_css_page_size=True)
                if len(PdfReader(page_path).pages) != 1:
                    raise ValueError(f"El Documento {index} debe ocupar exactamente una página.")
                page_paths.append(str(page_path))
            browser.close()
        subprocess.run(
            ["swift", str(ROOT / "scripts/combinar-paginas-pdf.swift"), str(OUTPUT), *page_paths],
            check=True,
        )


if __name__ == "__main__":
    main()
