"""Redraw the railway exam map, using the attributed local geographic base."""
from copy import deepcopy
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
SOURCE = "https://drive.google.com/file/d/1AB2mINqhAsMRg7G58XDM_yIMiuIh7qpV/view"

# Coordinates locate cities; connecting lines are schematic, not track surveys.
CITIES = {
    "Gijón": (-5.66, 43.54, -8, -15), "Oviedo": (-5.85, 43.36, -52, -2),
    "Sama de Langreo": (-5.68, 43.30, -85, 18),
    "Santander": (-3.81, 43.46, -26, -13), "Bilbao": (-2.94, 43.26, -8, -13),
    "Irún": (-1.79, 43.34, 3, -15), "San Sebastián": (-1.98, 43.32, 13, 5),
    "Vitoria": (-2.67, 42.85, -42, 4), "Pamplona": (-1.64, 42.81, 8, 8),
    "Logroño": (-2.45, 42.47, 8, 5), "Burgos": (-3.70, 42.34, -9, 18),
    "León": (-5.57, 42.60, -8, -11), "Astorga": (-6.06, 42.46, -57, 3),
    "Palencia": (-4.53, 42.01, -57, -3), "Valladolid": (-4.72, 41.65, 8, 8),
    "Zamora": (-5.75, 41.50, -49, -1), "Medina": (-4.92, 41.31, 8, 8),
    "Salamanca": (-5.66, 40.97, -68, 14), "Ávila": (-4.70, 40.66, -33, 6),
    "Madrid": (-3.70, 40.42, 7, -5), "Aranjuez": (-3.61, 40.03, 8, 7),
    "Toledo": (-4.03, 39.86, -43, 12), "Alcázar": (-3.21, 39.39, -25, -9),
    "Ciudad Real": (-3.93, 38.99, -72, -3), "Badajoz": (-6.97, 38.88, -24, 19),
    "Albacete": (-1.86, 38.99, -40, 20), "Almansa": (-1.10, 38.87, -5, -12),
    "Xàtiva": (-0.52, 38.99, 10, 8), "Valencia": (-0.38, 39.47, -58, -2),
    "Grao": (-0.33, 39.45, 12, 4), "Alicante": (-0.48, 38.35, 7, 7),
    "Murcia": (-1.13, 37.98, 8, 2), "Cartagena": (-0.98, 37.60, 8, 8),
    "Córdoba": (-4.78, 37.89, -49, -5), "Sevilla": (-5.98, 37.39, -43, -4),
    "Jerez": (-6.14, 36.68, -47, -4), "Cádiz": (-6.29, 36.53, -49, 18),
    "Puerto de Santa María": (-6.23, 36.60, 8, 27), "Morón": (-5.46, 37.12, -9, 18),
    "Málaga": (-4.42, 36.72, 9, 10), "Granada": (-3.60, 37.18, 8, 5),
    "Zaragoza": (-0.88, 41.65, -38, -12), "Lérida": (0.62, 41.62, -5, -12),
    "Tarragona": (1.25, 41.12, -24, 20), "Barcelona": (2.17, 41.39, 8, 16),
    "Granollers": (2.29, 41.61, -58, 6), "Mataró": (2.44, 41.54, 14, 3),
    "Gerona": (2.82, 41.98, 8, -13),
}
ROUTES = {
    "early": [
        ["Barcelona", "Mataró"], ["Barcelona", "Granollers"], ["Barcelona", "Nudo Barcelona"],
        ["Madrid", "Aranjuez", "Alcázar", "Albacete"],
        ["Valencia", "Grao"], ["Valencia", "Xàtiva"], ["Gijón", "Sama de Langreo"],
    ],
    "middle": [
        ["Madrid", "Zaragoza"], ["Valladolid", "Palencia", "Burgos"], ["Almansa", "Xàtiva"],
    ],
    "late": [
        ["Gijón", "Oviedo", "Sama de Langreo"],
        ["Madrid", "Ávila", "Medina", "Valladolid"], ["Palencia", "León", "Astorga"],
        ["Palencia", "Santander"], ["Burgos", "Nudo norte"],
        ["Nudo norte", "Bilbao"], ["Nudo norte", "Vitoria", "Nudo vasco", "Pamplona"],
        ["Nudo vasco", "San Sebastián", "Irún"],
        ["Nudo norte", "Logroño", "Nudo Ebro", "Zaragoza"], ["Pamplona", "Nudo Ebro"],
        ["Medina", "Zamora"], ["Medina", "Salamanca"],
        ["Zaragoza", "Lérida", "Barcelona"], ["Lérida", "Tarragona", "Nudo Barcelona"],
        ["Tarragona", "Valencia"],
        ["Granollers", "Gerona"], ["Aranjuez", "Toledo"],
        ["Albacete", "Almansa", "Alicante"], ["Albacete", "Murcia", "Cartagena"],
        ["Alcázar", "Nudo central", "Córdoba", "Sevilla", "Nudo Sevilla", "Jerez", "Puerto de Santa María", "Cádiz"],
        ["Nudo central", "Ciudad Real", "Badajoz"], ["Nudo Sevilla", "Morón"],
        ["Córdoba", "Nudo andaluz", "Málaga"], ["Nudo andaluz", "Granada"],
    ],
}

JUNCTIONS = {
    "Nudo norte": (-2.90, 42.64),
    "Nudo vasco": (-2.30, 42.85),
    "Nudo Ebro": (-1.88, 42.38),
    "Nudo Barcelona": (1.96, 41.34),
    "Nudo central": (-3.46, 39.05),
    "Nudo Sevilla": (-5.78, 37.18),
    "Nudo andaluz": (-4.56, 37.02),
}


def point(name):
    lon, lat = JUNCTIONS[name] if name in JUNCTIONS else CITIES[name][:2]
    return 532 + 50 * lon, 2741.1 - 62 * lat


# Intermediate bends are traced from the 2007 exam image, then fitted to the
# geographic city positions. They remain schematic rather than surveyed tracks.
REFERENCE_BENDS = {
    ("Madrid", "Zaragoza"): [(296, 211), (314, 205), (320, 193), (332, 185),
                              (342, 170), (357, 166), (372, 163), (390, 163),
                              (405, 153), (418, 141)],
    ("Nudo central", "Córdoba"): [(305, 288), (302, 315), (300, 346),
                                   (295, 351), (272, 353), (245, 357)],
    ("Ciudad Real", "Badajoz"): [(286, 295), (272, 307), (254, 310), (236, 306),
                                  (225, 307), (215, 305), (210, 298), (200, 300),
                                  (190, 304), (180, 300), (167, 300), (147, 297)],
}


def segment_points(start, end):
    a, b = point(start), point(end)
    dx, dy = b[0] - a[0], b[1] - a[1]
    reference = REFERENCE_BENDS.get((start, end))
    if reference:
        rx, ry = reference[-1][0] - reference[0][0], reference[-1][1] - reference[0][1]
        denominator = rx * rx + ry * ry
        scale = (dx * rx + dy * ry) / denominator
        rotation = (dy * rx - dx * ry) / denominator
        return [(a[0] + scale * (x - reference[0][0]) - rotation * (y - reference[0][1]),
                 a[1] + rotation * (x - reference[0][0]) + scale * (y - reference[0][1]))
                for x, y in reference]
    length = (dx * dx + dy * dy) ** .5
    if length < 20:
        return [a, b]
    bend = min(length * .065, 6)
    return [a, *((a[0] + dx * t - dy / length * bend * offset,
                  a[1] + dy * t + dx / length * bend * offset)
                 for t, offset in ((.22, .45), (.43, -.35), (.68, .75), (.85, .3))), b]


def route_path(route):
    x, y = point(route[0])
    path = f"M{x:.1f},{y:.1f}"
    for start, end in zip(route, route[1:]):
        points = segment_points(start, end)
        if len(points) == 2:
            path += f" L{points[-1][0]:.1f},{points[-1][1]:.1f}"
            continue
        for current, following in zip(points[1:-1], points[2:]):
            mx, my = (current[0] + following[0]) / 2, (current[1] + following[1]) / 2
            path += f" Q{current[0]:.1f},{current[1]:.1f} {mx:.1f},{my:.1f}"
        path += f" L{points[-1][0]:.1f},{points[-1][1]:.1f}"
    return path


def generate():
    root = ET.fromstring(f"""<svg xmlns="{NS}" width="1800" height="1130" viewBox="0 70 900 565" role="img" aria-labelledby="title description">
      <title id="title">Construcción de los ferrocarriles en el siglo XIX</title>
      <desc id="description">Redibujo esquemático del mapa del examen de 2007, con su periodización: 1848–1855, 1855–1860 y 1860–1868. Las líneas unen localidades de referencia y no representan el trazado exacto de las vías. Se conserva el documento de examen para cotejo.</desc>
      <metadata>Fuente temática: {SOURCE}; recorte local assets/documentos/pdf-2007-2-1.jpeg. No se utiliza la imagen generada por IA como fuente de datos. Geografía: base nueva-planta.svg, INE 2018 y geoBoundaries ESP-ADM2-93216281; Menorca y países vecinos, Natural Earth (dominio público). Esquema derivado: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ .</metadata>
      <style>
        text{{font-family:"Times New Roman",Times,serif;fill:#25353b}}
        .city{{font-size:11px;paint-order:stroke;stroke:#fbfaf6;stroke-width:3px;stroke-linejoin:round}}
        .early{{stroke:#6d8b27}} .middle{{stroke:#2776a0}} .late{{stroke:#b0444d}}
        .route{{fill:none;stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round}}
      </style>
      <rect width="900" height="690" fill="#fbfaf6"/>
      <rect x="22" y="70" width="856" height="565" rx="12" fill="#eaf4f8" stroke="#d1dfe5"/>
      <g id="geography" transform="translate(35 75)"/>
      <g id="railways" transform="translate(35 75)"/>
      <g id="cities" transform="translate(35 75)"/>
      <g transform="translate(620 468)">
        <rect width="240" height="138" rx="9" fill="#fffdf8" stroke="#d1d5cd"/>
        <text x="16" y="25" font-size="14" font-weight="bold">Ferrocarriles construidos entre:</text>
        <path class="route early" d="M18 48H70"/><text x="83" y="53" font-size="14">1848 y 1855</text>
        <path class="route middle" d="M18 79H70"/><path d="M18 79H70" stroke="#dfbd4c" stroke-width="2.6" stroke-dasharray="5 6"/><text x="83" y="84" font-size="14">1855 y 1860</text>
        <path class="route late" d="M18 110H70"/><text x="83" y="115" font-size="14">1860 y 1868</text>
      </g>
    </svg>""")
    group = root.find(f"{{{NS}}}g[@id='geography']")
    base = ET.parse(ROOT / "assets/apuntes/nueva-planta.svg").getroot()
    geography = next(node for node in base if node.get("class") == "map-geography")
    land = [node for node in geography if node.tag.endswith("path") and node.get("class") == "land"]
    territories = [path for node in geography if node.get("class") == "territory"
                   for path in node.iter(f"{{{NS}}}path")]
    surroundings = json.loads((ROOT / "data/ferrocarriles-entorno.json").read_text())
    for name, rings in surroundings.items():
        path_data = " ".join(
            "M" + " L".join(f"{532 + 50 * lon:.2f},{2741.1 - 62 * lat:.2f}" for lon, lat in ring) + " Z"
            for ring in rings
        )
        shape = ET.Element(f"{{{NS}}}path", {"d": path_data, "data-country": name})
        (territories if name == "Menorca" else land).append(shape)
    defs = ET.SubElement(root, f"{{{NS}}}defs")
    clip = ET.SubElement(defs, f"{{{NS}}}clipPath", {"id": "map-clip"})
    ET.SubElement(clip, f"{{{NS}}}rect", {"x": "-13", "y": "-5", "width": "856", "height": "565", "rx": "12"})
    group.set("clip-path", "url(#map-clip)")
    blur = ET.SubElement(defs, f"{{{NS}}}filter", {"id": "coast-blur", "x": "-50%", "y": "-50%",
                                                       "width": "200%", "height": "200%"})
    ET.SubElement(blur, f"{{{NS}}}feGaussianBlur", {"stdDeviation": "2"})
    mask = ET.SubElement(defs, f"{{{NS}}}mask", {"id": "sea-mask", "maskUnits": "userSpaceOnUse",
                                                    "x": "-50", "y": "-50", "width": "1000", "height": "800"})
    ET.SubElement(mask, f"{{{NS}}}rect", {"x": "-50", "y": "-50", "width": "1000",
                                               "height": "800", "fill": "white"})
    for path in land + territories:
        shape = deepcopy(path)
        shape.attrib.update(fill="black", stroke="black", **{"stroke-width": "4" if path in land else ".5"})
        mask.append(shape)
    for path in land:
        shape = deepcopy(path)
        shape.attrib.update(fill="#e5e3d8", stroke="#819092", **{"stroke-width": ".7"})
        group.append(shape)
    shadow = ET.SubElement(group, f"{{{NS}}}g", {"mask": "url(#sea-mask)", "aria-hidden": "true"})
    for path in territories:
        for width, opacity, filtered in (("7", ".3", True), ("1.7", ".4", False)):
            shape = deepcopy(path)
            shape.attrib.update(fill="none", stroke="#0861a3", opacity=opacity, **{"stroke-width": width})
            if filtered:
                shape.set("filter", "url(#coast-blur)")
            shadow.append(shape)
    for path in territories:
        shape = deepcopy(path)
        shape.attrib.update(fill="#f4efe0", stroke="#f4efe0", **{"stroke-width": ".5"})
        group.append(shape)
    rails = root.find(f"{{{NS}}}g[@id='railways']")
    for period, routes in ROUTES.items():
        for route in routes:
            path = route_path(route)
            ET.SubElement(rails, f"{{{NS}}}path", {"d": path, "class": f"route {period}"})
            if period == "middle":
                ET.SubElement(rails, f"{{{NS}}}path", {
                    "d": path, "fill": "none", "stroke": "#dfbd4c",
                    "stroke-width": "2.6", "stroke-dasharray": "5 6",
                })
    cities = root.find(f"{{{NS}}}g[@id='cities']")
    for name, (_, _, dx, dy) in CITIES.items():
        x, y = point(name)
        ET.SubElement(cities, f"{{{NS}}}circle", {"cx": str(x), "cy": str(y), "r": "2.4", "fill": "#303c3d"})
        ET.SubElement(cities, f"{{{NS}}}text", {"x": str(x + dx), "y": str(y + dy), "class": "city"}).text = name
    ET.ElementTree(root).write(ROOT / "assets/documentos/mapa-ferrocarriles-siglo-xix-vector.svg", encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    generate()
