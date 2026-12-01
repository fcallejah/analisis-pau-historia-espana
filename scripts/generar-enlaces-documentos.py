"""Generate static sharing pages and JPEG previews for GitHub Pages crawlers."""
import argparse
import base64
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://fcallejah.github.io/analisis-pau-historia-espana/"
FONT = ROOT / "assets/fonts/RobotoCondensed-Regular.ttf"


def records_and_targets():
    data = json.loads((ROOT / "data/documentos.json").read_text())
    records = {record["id"]: record for record in data["documents"]}
    records.update({record["id"]: record for record in
                    json.loads((ROOT / "data/documentos-propios.json").read_text())["documents"]})
    targets = {identity: identity for identity in records}
    for group in data["textGroups"]:
        for identity in group:
            targets[identity] = group[0]
    if any(not re.fullmatch(r"[a-z0-9][a-z0-9-]*", identity) for identity in targets):
        raise ValueError("Identificador de documento no compatible con las páginas estáticas")
    return records, targets


def page_html(identity, record, target):
    title = escape(record["title"], quote=True)
    description = escape(f'{record["date"]} · ' + " · ".join(record["tags"]), quote=True)
    page_url = SITE + f"compartir/{identity}.html"
    image_url = SITE + f"assets/compartir/{target}.jpg"
    destination = "../documentos.html#documento=" + quote(target, safe="")
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} · PAU Historia de España</title>
  <meta name="description" content="{description}">
  <link rel="canonical" href="{page_url}">
  <meta property="og:type" content="article">
  <meta property="og:locale" content="es_ES">
  <meta property="og:site_name" content="PAU Historia de España">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:url" content="{page_url}">
  <meta property="og:image" content="{image_url}">
  <meta property="og:image:type" content="image/jpeg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="Vista previa: {title}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:image" content="{image_url}">
  <script>location.replace({json.dumps(destination)});</script>
</head>
<body>
  <h1>{title}</h1>
  <p>{description}</p>
  <p><a href="{destination}">Abrir el documento y practicar su comentario</a></p>
  <img src="../assets/compartir/{target}.jpg" width="1200" height="630" alt="Vista previa: {title}">
</body>
</html>
"""


def lines_of(text, draw, font, width):
    lines = []
    for paragraph in text.splitlines():
        line = ""
        for word in paragraph.split():
            trial = f"{line} {word}".strip()
            if line and draw.textlength(trial, font=font) > width:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
    return lines


def preview_image(record, page):
    canvas = Image.new("RGB", (1200, 630), "#fbfaf6")
    draw = ImageDraw.Draw(canvas)
    title_font = ImageFont.truetype(str(FONT), 39)
    title_lines = lines_of(record["title"], draw, title_font, 1120)
    for index, line in enumerate(title_lines[:2]):
        draw.text((40, 24 + index * 44), line, font=title_font, fill="#29332c")
    top = 125
    image = record.get("image") or record.get("tableImage")
    tables = record.get("tables") or ([record["table"]] if record.get("table") else [])
    if not image and tables and tables[0].get("chart", {}).get("svg"):
        image = {"src": "assets/documentos/" + tables[0]["chart"]["svg"]}
    if image:
        path = ROOT / image["src"]
        if path.suffix == ".svg":
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            page.set_content(f'<body style="margin:0;background:white"><img style="display:block;width:1200px;height:800px;object-fit:contain" src="data:image/svg+xml;base64,{encoded}"></body>')
            page.locator("img").evaluate("img => img.decode()")
            picture = Image.open(BytesIO(page.locator("img").screenshot())).convert("RGB")
        else:
            with Image.open(path) as source:
                picture = source.convert("RGBA")
                background = Image.new("RGBA", picture.size, "white")
                background.alpha_composite(picture)
                picture = background.convert("RGB")
        crop = image.get("crop")
        if crop:
            sx, sy = picture.width / crop["imageWidth"], picture.height / crop["imageHeight"]
            left, upper = -crop["left"] * sx, -crop["top"] * sy
            picture = picture.crop((round(left), round(upper),
                                    round(left + crop["width"] * sx),
                                    round(upper + crop["height"] * sy)))
        picture = ImageOps.contain(picture, (1120, 440), Image.Resampling.LANCZOS)
        canvas.paste(picture, ((1200 - picture.width) // 2, top + (440 - picture.height) // 2))
    else:
        source = record.get("studyCompilation", record)
        text = "\n\n".join(source.get("text", []))
        if not text and tables:
            table = tables[0]
            text = table["caption"] + "\n" + " | ".join(table["headers"]) + "\n"
            text += "\n".join(" | ".join(map(str, row)) for row in table["rows"])
        if not text:
            raise ValueError(f'Sin contenido para la miniatura: {record["id"]}')
        font = ImageFont.truetype(str(FONT), 30)
        lines = lines_of(text, draw, font, 1090)
        for index, line in enumerate(lines[:11]):
            draw.text((48, top + index * 37), line, font=font, fill="#313b36")
        if len(lines) > 11:
            draw.rectangle((40, 525, 1160, 570), fill="#fbfaf6")
            draw.text((48, 529), "[...]", font=font, fill="#313b36")
    draw.line((40, 587, 1160, 587), fill="#cec7da", width=2)
    draw.text((40, 599), "PAU · Historia de España · Banco de documentos",
              font=ImageFont.truetype(str(FONT), 20), fill="#60467b")
    return canvas


def generate(check=False):
    records, targets = records_and_targets()
    pages = ROOT / "compartir"
    images = ROOT / "assets/compartir"
    if check:
        for identity, target in targets.items():
            path = pages / f"{identity}.html"
            if not path.is_file() or path.read_text() != page_html(identity, records[target], target):
                raise ValueError(f"Página ausente o desactualizada: {identity}")
        for target in set(targets.values()):
            with Image.open(images / f"{target}.jpg") as image:
                if image.size != (1200, 630) or image.format != "JPEG":
                    raise ValueError(f"Miniatura no válida: {target}")
        return
    from playwright.sync_api import sync_playwright
    pages.mkdir(exist_ok=True)
    images.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--disable-gpu"])
        try:
            page = browser.new_page(viewport={"width": 1200, "height": 800}, device_scale_factor=1)
            for target in sorted(set(targets.values())):
                preview_image(records[target], page).save(images / f"{target}.jpg", quality=86, optimize=True)
        finally:
            browser.close()
    for identity, target in targets.items():
        (pages / f"{identity}.html").write_text(page_html(identity, records[target], target), encoding="utf-8")
    print(f"{len(targets)} enlaces y {len(set(targets.values()))} miniaturas generados.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Comprobar páginas y dimensiones sin regenerarlas")
    generate(parser.parse_args().check)
