# 🛠️ Mantenimiento

[← Volver al README](../README.md) · [Guía de uso](guia-de-uso.md) · [Fuentes y créditos](fuentes-y-creditos.md)

## 🚀 Entorno local

La aplicación es un sitio estático: para usarla no hace falta compilar ni instalar dependencias. Desde la raíz:

```bash
python3 -m http.server 8765
```

Abre `http://localhost:8765/`. Para probarla desde otro dispositivo de la misma red, utiliza la dirección IP del equipo que ejecuta el servidor. El servidor expone los archivos del directorio servido; úsalo solo en redes de confianza. Las funciones de servicio sin conexión requieren HTTPS o `localhost`.

## 🗂️ Estructura

| Ruta | Contenido |
| --- | --- |
| `index.html`, `app.js`, `generador.js`, `examen.js` | Portada, preguntas cortas y simulacros. |
| `documentos.html`, `documentos.js`, `mis-documentos.html` | Banco y colección personal. |
| `almacen-examenes.html`, `archivo-examenes.js` | Página del almacén y selección de exámenes por curso. |
| `apuntes/`, `apuntes.js` | Páginas por bloque y funciones compartidas. |
| `data/documentos.json`, `data/documentos-propios.json` | Corpus documental, apariciones, inventario y materiales propios. |
| `data/preguntas-cortas.json`, `generador.js` | Preguntas del corpus y fichas de práctica. |
| `assets/`, `compartir/` | Recursos locales y páginas de enlaces con miniatura. |
| `scripts/`, `sw.js` | Importación, generación y comprobaciones; caché de la web. |

## 🧾 Datos y fuentes

Al añadir materiales, conserva identificadores, procedencia, selecciones y apariciones; actualiza el inventario de `coverage` y la cobertura visible. El manifiesto y las claves de aparición deben seguir siendo coherentes. No presentes reconstrucciones como originales ni atribuyas a un examen los materiales de elaboración propia. Las cautelas se detallan en [Fuentes y créditos](fuentes-y-creditos.md) y en los metadatos de cada ficha.

Para actualizar un bloque de apuntes del 1 al 5, descarga su exportación HTML y ejecuta, por ejemplo:

```bash
python3 scripts/importar-apuntes.py 1 ruta/al-archivo.html
```

Revisa los cambios frente al original. Si el índice de la fuente está desactualizado, `--rebuild-index` permite reconstruirlo explícitamente.

## 🖼️ Miniaturas y PDF

Después de modificar materiales que afecten a los enlaces para compartir, regenera las páginas y miniaturas con Pillow, Playwright y Chromium disponibles:

```bash
python3 scripts/generar-enlaces-documentos.py
python3 scripts/generar-enlaces-documentos.py --check
```

La versión local reconstruida del examen de 1996 se genera con `python3 scripts/reconstruir-1995-96.py`; requiere `pypdf`, Playwright con Chromium y Swift/PDFKit. El almacén enlaza la copia aportada en Drive, por lo que regenerar el archivo local no actualiza esa copia.

## ✅ Comprobaciones

Los scripts de pruebas pueden requerir bibliotecas y navegadores adicionales. Ejemplos:

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/verify_archive_page_browser.py
python3 scripts/verify_documents_browser.py
```

Las comprobaciones de navegador requieren Playwright para Python, sus navegadores instalados y el servidor local en el puerto 8765. Escoge las pruebas pertinentes para el cambio y revisa sus dependencias y resultados.

## 🌍 Publicación y caché

En GitHub Pages, configura **Settings → Pages → Deploy from a branch**, con `main` y la raíz (`/`), y publica los cambios mediante el flujo habitual del repositorio. Los recursos usan rutas relativas.

`sw.js` gestiona los recursos precargados. Al modificarlos, actualiza la versión de `CACHE` y las versiones de recursos correspondientes. Una nueva versión del service worker puede esperar a que se cierren las pestañas de la anterior.

## 🗃️ Registro anterior

El [README histórico](historico-desarrollo.md) conserva íntegramente el contenido previo a la reorganización, incluidas fuentes y decisiones detalladas. Es una instantánea, no una especificación actual: puede contener datos o instrucciones superados.
