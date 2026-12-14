"""Genera docs/INFORME.pdf a partir de docs/INFORME.md.

Requiere: markdown, playwright y Chromium instalado (solo para regenerar el PDF).
No es necesario para ejecutar SecureTask.
"""
import html
import re
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent
FUENTE = DOCS / "INFORME.md"
SALIDA_HTML = DOCS / "informe.html"
SALIDA_PDF = DOCS / "INFORME.pdf"

CSS = """
:root { --verde: #0b5f57; --verde-oscuro: #0b3d38; --tinta: #1e2b28; --suave: #5b6f6a; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 10.4pt;
       line-height: 1.5; color: var(--tinta); margin: 0; }
h1, h2, h3, h4 { font-family: "Segoe UI", Arial, sans-serif; color: var(--verde-oscuro); }
h2 { page-break-before: always; font-size: 18pt; color: var(--verde);
     border-bottom: 2px solid var(--verde); padding-bottom: 2mm; margin: 0 0 5mm; }
h3 { font-size: 13pt; margin: 6mm 0 2mm; page-break-after: avoid; }
p { margin: 0 0 3mm; text-align: justify; }
ul, ol { margin: 0 0 3mm 6mm; padding: 0; }
li { margin-bottom: 1.2mm; }
table { width: 100%; border-collapse: collapse; margin: 3mm 0 5mm; font-size: 8.7pt; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #b9d0ca; padding: 1.6mm 2mm; vertical-align: top; text-align: left; }
th { background: #e6f2ef; color: var(--verde-oscuro); }
code { font-family: "Cascadia Code", Consolas, monospace; font-size: 8.4pt;
       background: #f0f5f3; padding: 0 1mm; border-radius: 2px; }
pre { background: #f4f7f6; border-left: 3px solid var(--verde); padding: 3mm;
      font-size: 8.2pt; white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
img { max-width: 100%; page-break-inside: avoid; }
img[src*="arquitectura"] { display: block; width: 86%; margin: 4mm auto; border: 1px solid #c9dbd6; }
img[src*="capturas"] { display: block; width: 82%; margin: 4mm auto; border: 1px solid #c9dbd6; }
blockquote { border-left: 3px solid #b45309; background: #fff7e8; margin: 4mm 0;
             padding: 2mm 4mm; font-size: 9.6pt; }
a { color: var(--verde); text-decoration: none; }
.cover { page-break-after: always; padding: 24mm 8mm 8mm; }
.cover-kicker { text-transform: uppercase; letter-spacing: .12em; color: var(--verde);
                font-weight: 700; font-size: 9pt; margin-bottom: 8mm; }
.cover-title { font-size: 46pt; line-height: 1; margin: 0 0 4mm; color: var(--verde-oscuro); }
.cover-subtitle { font-size: 16pt; color: #33544e; margin: 0 0 4mm; }
.cover-line { font-size: 11pt; color: var(--suave); margin-bottom: 18mm; }
.cover-data { width: 100%; border-collapse: collapse; font-size: 10pt; }
.cover-data th { width: 30mm; text-align: left; color: var(--verde); border: none;
                 border-bottom: 1px solid #d7e5e1; padding: 2.5mm 2mm 2.5mm 0; background: none; }
.cover-data td { border: none; border-bottom: 1px solid #d7e5e1; padding: 2.5mm 0; }
.cover-note { margin-top: 18mm; font-size: 8.6pt; color: var(--suave);
              border-top: 1px solid #c9dbd6; padding-top: 3mm; text-align: left; }
.page-break { page-break-before: always; height: 0; }
.toc { page-break-after: always; }
.toc h2 { page-break-before: avoid; }
.toc ul { list-style: none; margin: 0; padding-left: 0; }
.toc li { margin: 1mm 0; }
.toc .toc-h2 > a { font-weight: 700; }
.toc ul ul { padding-left: 7mm; font-size: 9.4pt; }
"""


def construir_indice(tokens):
    """Convierte los tokens del TOC de Markdown en una lista HTML de dos niveles."""
    partes = ['<nav class="toc"><h2>Contenido</h2><ul>']
    for token in tokens:
        if token["level"] != 2:
            continue
        partes.append(
            f'<li class="toc-h2"><a href="#{token["id"]}">{html.escape(token["name"])}</a>')
        hijos = [c for c in token.get("children", []) if c["level"] == 3]
        if hijos:
            partes.append("<ul>")
            for hijo in hijos:
                partes.append(
                    f'<li><a href="#{hijo["id"]}">{html.escape(hijo["name"])}</a></li>')
            partes.append("</ul>")
        partes.append("</li>")
    partes.append("</ul></nav>")
    return "".join(partes)


def main():
    texto = FUENTE.read_text(encoding="utf-8")
    md = markdown.Markdown(extensions=["extra", "toc", "sane_lists", "md_in_html"])
    cuerpo = md.convert(texto)
    indice = construir_indice(md.toc_tokens)
    # El comentario del Markdown puede quedar envuelto en <p>; se cubren ambas formas.
    if "<!-- TOC -->" in cuerpo:
        cuerpo = cuerpo.replace("<!-- TOC -->", indice, 1)
    elif "<p><!-- TOC --></p>" in cuerpo:
        cuerpo = cuerpo.replace("<p><!-- TOC --></p>", indice, 1)
    else:
        cuerpo = re.sub(r"<p>\s*<!-- TOC -->\s*</p>", indice, cuerpo, count=1)

    documento = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>SecureTask · Informe técnico</title>
<style>{CSS}</style>
</head>
<body>
{cuerpo}
</body>
</html>"""
    SALIDA_HTML.write_text(documento, encoding="utf-8")
    print(f"HTML: {SALIDA_HTML}")

    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=True)
        pagina = navegador.new_page()
        pagina.goto(SALIDA_HTML.as_uri(), wait_until="load")
        pagina.pdf(
            path=str(SALIDA_PDF), format="A4", print_background=True,
            display_header_footer=True,
            header_template="<span></span>",
            footer_template=(
                '<div style="width:100%;font-size:8px;color:#5b6f6a;'
                'text-align:center;font-family:Arial,sans-serif;">'
                'SecureTask · Informe técnico · '
                '<span class="pageNumber"></span> / <span class="totalPages"></span>'
                "</div>"
            ),
            margin={"top": "18mm", "bottom": "20mm", "left": "18mm", "right": "18mm"},
        )
        navegador.close()
    print(f"PDF: {SALIDA_PDF}")


if __name__ == "__main__":
    main()
