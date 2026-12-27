"""Reconstruye el suplente de junio de 2018 (suplente ordinaria) de Historia de España.

La Junta no lo publicó. El texto sigue las dos imágenes publicadas por José Enrique Viola
Nevado (Lyceo Hispánico, 13-05-2019), hechas a partir de fotografías del original que
proyectaron ponentes de la Universidad de Sevilla el 30-04-2019:
https://enriqueviolanevado.blogspot.com/2019/05/el-examen-suplementario-de-junio-de-las.html

La maqueta copia la de los exámenes oficiales: cajas y sangrías medidas en los de 2017-18,
alturas de cada línea tomadas de esas imágenes y logotipo extraído del examen oficial de
junio de 2017 (curso 2016-17). Las tipografías Liberation Serif y Liberation Sans Narrow
tienen las mismas métricas que Times New Roman y Arial Narrow, las de los originales.
"""
from base64 import b64encode
from io import BytesIO
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/documentos/2017-2018-suplente-ordinaria.pdf"
LOGO = ROOT / "scripts/recursos/logo-universidades-andalucia.jpg"

# "tops" son las alturas (en puntos, desde el borde superior) de: OPCIÓN, TEMA y, para cada
# cuestión, su enunciado y los apartados a) y b).
OPTIONS = {
    "A": {
        "lead": "Responda al tema ",
        "theme": "El Sexenio Revolucionario (1868-1874): intentos democratizadores. De la revolución al ensayo republicano",
        "questions": (
            ("¿Qué monarquía llegó a su fin en el año 711?",
             "Describa las causas de la invasión musulmana y su rápida expansión en la Península"),
            ("¿En qué siglo se produce la toma de Granada por los Reyes Católicos?",
             "Describa brevemente las características básicas de la monarquía autoritaria"),
            ("¿Cómo se llamó el partido político oficial de la Dictadura de Primo de Rivera?",
             "Explique brevemente las características de dicho periodo"),
        ),
        "tops": (246.6, 286, (345.6, 385, 405), (477, 516.5, 536.3), (610, 649, 669)),
    },
    "B": {
        "lead": "Responda al tema: ",
        "theme": "La Segunda República. La Constitución de 1931. Política de reformas y realizaciones culturales. Reacciones antidemocráticas",
        "questions": (
            ("¿Qué rey de España es representativo del Despotismo Ilustrado?",
             "Explique brevemente las medidas reformistas llevadas a cabo durante su reinado"),
            ("¿Con qué nombre se denomina a los españoles que se mostraron favorables al gobierno de José I?",
             "Explique brevemente las razones que tenían para ello"),
            ("¿A qué período histórico corresponde la Constitución de 1876?",
             "Describa brevemente las características esenciales de dicha Constitución"),
        ),
        "tops": (252.5, 296, (354.5, 394, 414), (472, 512, 545.6), (591, 630.5, 650.3)),
    },
}

TEMPLATE = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><style>
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; width: 595.28pt; height: 841.89pt; }
body { position: relative; color: #000; background: #fff; font: 12pt/13.8pt "Liberation Sans Narrow", "Arial Narrow", sans-serif; }
p { position: absolute; margin: 0; white-space: nowrap; }
.box { position: absolute; left: 49.6pt; width: 510.6pt; border: .5pt solid #000; }
.header-box { top: 47.6pt; height: 67pt; }
.instructions-box { top: 127.9pt; height: 92.8pt; }
.logo { position: absolute; left: 53.7pt; top: 50.8pt; width: 57pt; height: 58.7pt; }
.title, .course, .subject { font-family: "Liberation Serif", "Times New Roman", serif; text-align: center; }
.title, .course { left: 130.5pt; width: 285pt; }
.subject { left: 435.3pt; width: 114.9pt; font-weight: 700; font-size: 10pt; line-height: 10pt; }
.title { font-weight: 700; line-height: 12pt; }
.course { font-size: 10pt; line-height: 10pt; }
.instructions { left: 130.5pt; font-size: 10pt; font-weight: 700; line-height: 10pt; }
.option-title { left: 49.9pt; width: 509.9pt; text-align: center; font-weight: 700; line-height: 12pt; }
.theme, .question { white-space: normal; text-align: justify; }
.theme { left: 63.9pt; width: 467.4pt; padding-left: 35.5pt; text-indent: -35.5pt; }
.heading { left: 63.9pt; line-height: 12pt; }
.question { left: 99.3pt; width: 432pt; padding-left: 14pt; text-indent: -14pt; }
.note { left: 49.9pt; bottom: 30pt; width: 509.9pt; white-space: normal; font: 7pt/9pt "Liberation Sans", Arial, sans-serif; color: #555; }
</style></head><body>
<div class="box header-box"></div>
<img class="logo" alt="" src="__LOGO__">
<p class="title" style="top: 65.8pt">PRUEBA DE ACCESO Y ADMISIÓN A LA</p>
<p class="title" style="top: 80.2pt">UNIVERSIDAD</p>
<p class="course" style="top: 95pt">CURSO 2017-2018</p>
<p class="subject" style="top: 65.8pt">HISTORIA</p>
<p class="subject" style="top: 80.2pt">DE</p>
<p class="subject" style="top: 95pt">ESPAÑA</p>
<div class="box instructions-box"></div>
<p class="instructions" style="left: 56.8pt; top: 130.3pt">Instrucciones:</p>
<p class="instructions" style="top: 130.3pt">a) Duración: 1 hora y 30 minutos.</p>
<p class="instructions" style="top: 147.6pt">b) El alumno ha de elegir una de las dos opciones</p>
<p class="instructions" style="top: 161.9pt">c) La prueba consistirá en la respuesta a las tres preguntas planteadas y el desarrollo del tema propuesto</p>
<p class="instructions" style="top: 176.1pt">d) La prueba se valorará de 0 a 10 atendiendo a los siguientes criterios: el conocimiento del tema que se</p>
<p class="instructions" style="top: 187.6pt">plantea se valorará entre 0 y 5’5 puntos, y cada una de las preguntas, con sus correspondientes apartados,</p>
<p class="instructions" style="top: 199.3pt">entre 0 y 1’5 puntos)</p>
__CONTENT__
<p class="note">Reconstrucción no oficial del suplente de junio de 2018; no es un facsímil. La Junta de Andalucía no publicó esta prueba. Fuente: J. E. Viola Nevado, «El Examen Suplementario de Junio de las Propuestas del Curso 2017 - 2018», blog Lyceo Hispánico, 13 de mayo de 2019, a partir de fotografías del original proyectado por ponentes de la Universidad de Sevilla el 30 de abril de 2019.</p>
</body></html>
"""


def page_html(letter):
    option = OPTIONS[letter]
    option_top, theme_top, *block_tops = option["tops"]
    content = [
        f'<p class="option-title" style="top: {option_top + 0.4:.1f}pt"><b>OPCIÓN {letter}</b></p>',
        f'<p class="theme" style="top: {theme_top - 0.1:.1f}pt"><b>TEMA:</b> {option["lead"]}<b>{option["theme"]}</b></p>',
    ]
    names = ("PRIMERA", "SEGUNDA", "TERCERA")
    for name, (first, second), (heading, a, b) in zip(names, option["questions"], block_tops):
        content += [
            f'<p class="heading" style="top: {heading + 0.4:.1f}pt"><b>{name} CUESTIÓN.</b> Responda a las siguientes preguntas:</p>',
            f'<p class="question" style="top: {a - 0.1:.1f}pt">a) {first}</p>',
            f'<p class="question" style="top: {b - 0.1:.1f}pt">b) {second}</p>',
        ]
    logo = "data:image/jpeg;base64," + b64encode(LOGO.read_bytes()).decode("ascii")
    return TEMPLATE.replace("__LOGO__", logo).replace("__CONTENT__", "\n".join(content))


def main():
    writer = PdfWriter()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--disable-gpu"])
        page = browser.new_page()
        for letter in OPTIONS:
            page.set_content(page_html(letter), wait_until="load")
            problems = page.evaluate("""() => {
                const found = [];
                const lines = [...document.querySelectorAll('p')];
                const rects = lines.map((p) => { const r = document.createRange(); r.selectNodeContents(p); return r.getBoundingClientRect(); });
                rects.forEach((a, i) => {
                    if (a.right > 560.3 * 4 / 3 || a.bottom > 841.89 * 4 / 3) found.push('fuera: ' + lines[i].textContent.slice(0, 40));
                    rects.forEach((b, j) => {
                        const x = Math.min(a.right, b.right) - Math.max(a.left, b.left);
                        const y = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
                        if (i < j && x > 1 && y > 3) found.push('solapa: ' + lines[i].textContent.slice(0, 30) + ' / ' + lines[j].textContent.slice(0, 30));
                    });
                });
                return found;
            }""")
            if problems:
                raise ValueError(f"Opción {letter}: {problems}")
            sheet = PdfReader(BytesIO(page.pdf(print_background=True, prefer_css_page_size=True)))
            if len(sheet.pages) != 1:
                raise ValueError(f"La opción {letter} debe ocupar una página.")
            writer.add_page(sheet.pages[0])
        browser.close()
    writer.add_metadata({"/Title": "Historia de España · Suplente ordinaria 2018 (reconstruido)"})
    with OUTPUT.open("wb") as stream:
        writer.write(stream)


if __name__ == "__main__":
    main()
