"""Genera docs/PRESENTACION.pptx a partir de contenido real del proyecto.

Requiere python-pptx y Pillow. Las imágenes son capturas y diagramas reales de
docs/evidencias. No usa plantillas externas ni recursos de red.
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

DOCS = Path(__file__).resolve().parent
EVIDENCIAS = DOCS / "evidencias"
CAPTURAS = EVIDENCIAS / "capturas"
SALIDA = DOCS / "PRESENTACION.pptx"

FONDO = "F7F8F4"
BLANCO = "FFFFFF"
VERDE = "0B5F57"
VERDE_OSCURO = "0B3D38"
MENTA = "E6F2EF"
MENTA_BORDE = "9FC4BC"
TINTA = "1E2B28"
SUAVE = "5B6F6A"
AMBAR = "B45309"
AMBAR_FONDO = "FFF7E8"
GRIS = "EEF3F1"

ANCHO = 13.333
ALTO = 7.5

prs = Presentation()
prs.slide_width = Inches(ANCHO)
prs.slide_height = Inches(ALTO)
BLANK = prs.slide_layouts[6]


def color(hexadecimal):
    return RGBColor.from_string(hexadecimal)


def slide_nueva(fondo=FONDO):
    slide = prs.slides.add_slide(BLANK)
    relleno = slide.background.fill
    relleno.solid()
    relleno.fore_color.rgb = color(fondo)
    return slide


def caja(slide, x, y, w, h, relleno=BLANCO, borde=MENTA_BORDE, radio=0.12):
    forma = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    forma.adjustments[0] = radio
    forma.fill.solid()
    forma.fill.fore_color.rgb = color(relleno)
    if borde:
        forma.line.color.rgb = color(borde)
        forma.line.width = Pt(0.9)
    else:
        forma.line.fill.background()
    forma.shadow.inherit = False
    return forma


def texto(slide, x, y, w, h, contenido, tam=14, negrita=False, tono=TINTA,
          alinear=PP_ALIGN.LEFT, anclaje=MSO_ANCHOR.TOP, fuente="Segoe UI",
          cursiva=False, interlineado=1.0):
    caja_texto = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    marco = caja_texto.text_frame
    marco.word_wrap = True
    marco.margin_left = 0
    marco.margin_right = 0
    marco.margin_top = 0
    marco.margin_bottom = 0
    marco.vertical_anchor = anclaje
    parrafo = marco.paragraphs[0]
    parrafo.alignment = alinear
    parrafo.line_spacing = interlineado
    agregar_tramos(parrafo, contenido, tam, negrita, tono, fuente, cursiva)
    return caja_texto


def agregar_tramos(parrafo, contenido, tam, negrita, tono, fuente, cursiva=False):
    """Interpreta **negrita** dentro de una línea de texto."""
    partes = contenido.split("**")
    for indice, parte in enumerate(partes):
        if not parte:
            continue
        tramo = parrafo.add_run()
        tramo.text = parte
        tramo.font.name = fuente
        tramo.font.size = Pt(tam)
        tramo.font.bold = negrita or indice % 2 == 1
        tramo.font.italic = cursiva
        tramo.font.color.rgb = color(tono)


def vinetas(slide, x, y, w, h, elementos, tam=13, tono=TINTA, separacion=7,
            color_vineta=VERDE, interlineado=1.08):
    caja_texto = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    marco = caja_texto.text_frame
    marco.word_wrap = True
    marco.margin_left = 0
    marco.margin_right = 0
    marco.margin_top = 0
    marco.margin_bottom = 0
    for indice, elemento in enumerate(elementos):
        parrafo = marco.paragraphs[0] if indice == 0 else marco.add_paragraph()
        parrafo.space_after = Pt(separacion)
        parrafo.line_spacing = interlineado
        ppr = parrafo._p.get_or_add_pPr()
        ppr.set("marL", str(int(Inches(0.24))))
        ppr.set("indent", str(-int(Inches(0.24))))
        from pptx.oxml.ns import qn
        from pptx.oxml.xmlchemy import OxmlElement

        fuente = OxmlElement("a:buFont")
        fuente.set("typeface", "Arial")
        signo = OxmlElement("a:buChar")
        signo.set("char", "•")
        ppr.append(fuente)
        ppr.append(signo)
        agregar_tramos(parrafo, elemento, tam, False, tono, "Segoe UI")
        # El color de la viñeta no se puede fijar por run; se mantiene discreto.
    return caja_texto


def encabezado(slide, seccion, titulo, numero, bloque):
    texto(slide, 0.72, 0.40, 11.5, 0.25, seccion.upper(), tam=10.5, negrita=True, tono=VERDE)
    texto(slide, 0.72, 0.66, 11.9, 0.72, titulo, tam=27, negrita=True, tono=VERDE_OSCURO,
          interlineado=0.95)
    franja = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.72), Inches(1.42), Inches(1.05), Inches(0.055)
    )
    franja.fill.solid()
    franja.fill.fore_color.rgb = color(AMBAR)
    franja.line.fill.background()
    franja.shadow.inherit = False
    pie(slide, numero, bloque)


def pie(slide, numero, bloque):
    linea = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.72), Inches(7.03), Inches(11.89), Inches(0.008)
    )
    linea.fill.solid()
    linea.fill.fore_color.rgb = color("D5E2DE")
    linea.line.fill.background()
    linea.shadow.inherit = False
    texto(slide, 0.72, 7.12, 5.4, 0.2, "SecureTask · Fases 1–5 · Diciembre 2026",
          tam=9, tono=SUAVE)
    texto(slide, 4.8, 7.12, 4.2, 0.2, bloque, tam=9, tono=SUAVE, alinear=PP_ALIGN.CENTER)
    texto(slide, 11.6, 7.12, 1.0, 0.2, f"{numero} / 10", tam=9, tono=SUAVE,
          alinear=PP_ALIGN.RIGHT)


def imagen(slide, ruta, x, y, w, h, borde=True):
    """Inserta una imagen contenida en la caja sin deformarla."""
    ancho_px, alto_px = Image.open(ruta).size
    escala = min(w / ancho_px, h / alto_px)
    ancho = ancho_px * escala
    alto = alto_px * escala
    x_final = x + (w - ancho) / 2
    y_final = y + (h - alto) / 2
    if borde:
        caja(slide, x_final - 0.045, y_final - 0.045, ancho + 0.09, alto + 0.09,
             relleno=BLANCO, borde="D5E2DE", radio=0.03)
    slide.shapes.add_picture(str(ruta), Inches(x_final), Inches(y_final),
                             Inches(ancho), Inches(alto))


def pastilla(slide, x, y, w, h, contenido, relleno=MENTA, tono=VERDE_OSCURO,
             tam=12, borde=MENTA_BORDE):
    forma = caja(slide, x, y, w, h, relleno=relleno, borde=borde, radio=0.5)
    marco = forma.text_frame
    marco.word_wrap = True
    marco.margin_left = Inches(0.08)
    marco.margin_right = Inches(0.08)
    marco.margin_top = 0
    marco.margin_bottom = 0
    marco.vertical_anchor = MSO_ANCHOR.MIDDLE
    parrafo = marco.paragraphs[0]
    parrafo.alignment = PP_ALIGN.CENTER
    agregar_tramos(parrafo, contenido, tam, True, tono, "Segoe UI")


# ---------------------------------------------------------------- 1. Portada
s = slide_nueva(VERDE_OSCURO)
# Círculos decorativos discretos.
for (x, y, d, tono) in ((10.4, 0.8, 2.4, "2F7A70"), (11.5, 2.1, 1.5, "2F7A70"),
                        (9.9, 4.5, 0.9, "B45309")):
    circulo = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    circulo.fill.background()
    circulo.line.color.rgb = color(tono)
    circulo.line.width = Pt(1.4)
    circulo.shadow.inherit = False

texto(s, 0.9, 1.05, 9.8, 0.3,
      "INTRODUCCIÓN A LA CRIPTOGRAFÍA Y A LA SEGURIDAD DE LA INFORMACIÓN",
      tam=11, negrita=True, tono="9FD3C8")
texto(s, 0.9, 1.55, 9.5, 1.25, "SecureTask", tam=60, negrita=True, tono=BLANCO)
texto(s, 0.9, 2.9, 8.3, 0.9,
      "Gestor de tareas personales con seguridad desde el diseño",
      tam=21, tono="CFE6E0")
regla = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(3.85),
                           Inches(1.1), Inches(0.06))
regla.fill.solid()
regla.fill.fore_color.rgb = color(AMBAR)
regla.line.fill.background()
regla.shadow.inherit = False
texto(s, 0.9, 4.15, 8.2, 0.4, "Informe técnico · Fases 1–5", tam=15, tono="CFE6E0")
texto(s, 0.9, 5.55, 8.6, 0.3, "Integrantes", tam=10.5, negrita=True, tono="9FD3C8")
texto(s, 0.9, 5.85, 9.6, 0.7,
      "[Nombre y apellidos 1]  ·  [Nombre y apellidos 2]  ·  [Nombre y apellidos 3]",
      tam=13, tono=BLANCO)
texto(s, 0.9, 6.62, 9.6, 0.3,
      "Diciembre de 2026 · Docente: [Nombre del docente] · [Institución]",
      tam=10.5, tono="9FD3C8")

# Indicadores de la portada.
for indice, (numero, etiqueta) in enumerate(
        (("12", "requisitos no funcionales"), ("35", "pruebas correctas"),
         ("0", "secretos entregados"))):
    y = 1.75 + indice * 1.35
    texto(s, 9.8, y, 1.1, 0.5, numero, tam=27, negrita=True, tono="F2C078")
    texto(s, 10.85, y + 0.12, 1.9, 0.6, etiqueta, tam=10.5, tono="CFE6E0")

# ---------------------------------------------------------------- 2. Problema
s = slide_nueva()
encabezado(s, "Planteamiento", "Una tarea también es un sistema de confianza",
           2, "Bloque 1 · Persona 1")

texto(s, 0.72, 1.66, 11.9, 0.35,
      "La aplicación concentra credenciales, datos personales, sesiones y recuperación de acceso.",
      tam=13, tono=SUAVE)

columnas = [
    ("Qué protegemos", MENTA, VERDE_OSCURO, [
        "**Credenciales:** contraseñas y segundo factor.",
        "**Tareas:** título y descripción personales.",
        "**Sesiones:** acceso activo en cada dispositivo.",
        "**Trazabilidad:** quién hizo qué y cuándo.",
    ]),
    ("Qué falla sin controles", AMBAR_FONDO, "7A4B00", [
        "Contraseñas en texto claro.",
        "SQL concatenado e IDOR.",
        "POST sin CSRF y XSS.",
        "Sesiones que nunca caducan.",
        "Mensajes que enumeran usuarios.",
        "Errores que muestran trazas.",
    ]),
    ("Nuestra regla de trabajo", BLANCO, VERDE_OSCURO, [
        "**Ningún control de seguridad** se considera terminado sin una prueba o evidencia reproducible.",
        "Cinco fases: puesta en marcha, endurecimiento, producto, identidad y documentación.",
        "Lo que no se ejecutó se declara como no ejecutado.",
    ]),
]
for indice, (titulo, relleno, tono, elementos) in enumerate(columnas):
    x = 0.72 + indice * 4.03
    caja(s, x, 2.12, 3.82, 3.55, relleno=relleno,
         borde=AMBAR if indice == 1 else MENTA_BORDE)
    texto(s, x + 0.24, 2.3, 3.3, 0.35, titulo, tam=15.5, negrita=True, tono=tono)
    vinetas(s, x + 0.24, 2.82, 3.32, 2.6, elementos, tam=11.4, tono=TINTA,
            separacion=6, interlineado=1.05)

banda = caja(s, 0.72, 5.96, 11.89, 0.78, relleno=MENTA, borde=MENTA_BORDE)
barra = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.72), Inches(5.96),
                           Inches(0.09), Inches(0.78))
barra.fill.solid()
barra.fill.fore_color.rgb = color(AMBAR)
barra.line.fill.background()
barra.shadow.inherit = False
texto(s, 1.02, 6.13, 11.2, 0.42,
      "5 fases  ·  una regla: cada control de seguridad tiene prueba automatizada o evidencia real.",
      tam=13.5, negrita=True, tono=VERDE_OSCURO)

# ---------------------------------------------------------------- 3. Arquitectura
s = slide_nueva()
encabezado(s, "Diseño", "Arquitectura: cuatro capas y una frontera de confianza",
           3, "Bloque 1 · Persona 1")

texto(s, 0.72, 1.68, 3.55, 0.3, "Vista general", tam=14, negrita=True, tono=VERDE)
vinetas(s, 0.72, 2.05, 3.55, 3.9, [
    "**Cliente:** HTML semántico, CSS y JavaScript propios; sin CDN ni código en línea.",
    "**Flask:** CSRF, cabeceras, límite de peticiones, sesión y reglas de negocio.",
    "**SQLite:** usuarios, tareas, sesiones, códigos, auditoría e intentos.",
    "**instance/:** claves, base y log; fuera del repositorio y del ZIP.",
], tam=11.6, separacion=9)

imagen(s, EVIDENCIAS / "arquitectura.png", 4.55, 1.66, 8.06, 5.18)

# ---------------------------------------------------------------- 4. RNF
s = slide_nueva()
encabezado(s, "Trazabilidad", "12 RNF, 12 pruebas: la seguridad se demuestra",
           4, "Bloque 1 · Persona 1")

rnf = [
    ("01", "scrypt con sal", "longitud 12–128"),
    ("02", "validación y escape", "sin HTML confiable"),
    ("03", "SQL parametrizado", "también en filtros"),
    ("04", "solo tareas propias", "las ajenas dan 404"),
    ("05", "CSRF en todo POST", "SameSite=Strict"),
    ("06", "5 fallos → 15 min", "bloqueo temporal"),
    ("07", "TOTP + anti-replay", "RFC 6238"),
    ("08", "Fernet en reposo", "tareas y secreto TOTP"),
    ("09", "HTTPS y sesión 15 min", "cookie __Host-"),
    ("10", "auditoría sin secretos", "panel con rol"),
    ("11", "reset de un solo uso", "enlace de 10 min"),
    ("12", "20 POST/min → 429", "CAPTCHA tras 3 fallos"),
]
for indice, (numero, titulo, detalle) in enumerate(rnf):
    fila, columna = divmod(indice, 3)
    x = 0.72 + columna * 4.03
    y = 1.66 + fila * 1.17
    caja(s, x, y, 3.82, 1.02, relleno=BLANCO if fila % 2 == 0 else MENTA,
         borde=MENTA_BORDE)
    texto(s, x + 0.18, y + 0.15, 0.65, 0.28, numero, tam=15, negrita=True, tono=AMBAR)
    texto(s, x + 0.82, y + 0.13, 2.85, 0.3, titulo, tam=11.8, negrita=True,
          tono=VERDE_OSCURO)
    texto(s, x + 0.82, y + 0.47, 2.85, 0.28, detalle, tam=9.6, tono=SUAVE)

texto(s, 0.72, 6.45, 11.89, 0.35,
      "Cada fila está enlazada a una prueba de tests/ y a una salida real en docs/evidencias/.",
      tam=11.5, tono=SUAVE)
texto(s, 0.72, 6.76, 11.89, 0.3,
      "Resultado de la entrega: 35 passed in 15.74s  ·  12 pruebas originales conservadas  ·  23 añadidas.",
      tam=11.5, negrita=True, tono=VERDE)

# ---------------------------------------------------------------- 5. Fase 3
s = slide_nueva()
encabezado(s, "Fase 3", "De la lista a una herramienta usable y accesible",
           5, "Bloque 2 · Persona 2")

texto(s, 0.72, 1.68, 5.5, 0.3, "Producto", tam=14, negrita=True, tono=VERDE)
vinetas(s, 0.72, 2.03, 5.45, 4.15, [
    "**Tareas con contexto:** estado, prioridad y fecha límite; marca de vencida.",
    "**Búsqueda y filtros:** texto, estado, prioridad y orden; migración de bases antiguas.",
    "**Responsive real:** 1280 px y 360 px sin desbordamiento horizontal.",
    "**Claro y oscuro:** preferencia persistente y respeto del sistema.",
    "**Accesibilidad:** contraste AA medido (mínimo 6.36:1), teclado y saltar al contenido.",
    "**Sin CDN:** CSP estricta, JavaScript y CSS solo del propio origen.",
], tam=11.8, separacion=7)

imagen(s, CAPTURAS / "03-tareas-escritorio-claro.png", 6.45, 1.66, 6.16, 4.95)
texto(s, 6.45, 6.68, 6.16, 0.25,
      "Captura real · escritorio 1280 px · modo claro",
      tam=8.8, tono=SUAVE)
pastilla(s, 9.3, 6.66, 2.2, 0.3, "1 de 4 tras filtrar", relleno=MENTA, tam=9.5)

# ---------------------------------------------------------------- 6. Identidad
s = slide_nueva()
encabezado(s, "Fase 4", "Identidad en capas, no una sola puerta", 6, "Bloque 2 · Persona 2")

pasos = ["1 · Clave", "2 · TOTP", "3 · Sesión", "4 · Revocación"]
for indice, paso in enumerate(pasos):
    x = 0.72 + indice * 3.06
    pastilla(s, x, 1.68, 2.72, 0.58, paso, relleno=MENTA, tam=13)
    if indice < 3:
        texto(s, x + 2.76, 1.78, 0.28, 0.3, "→", tam=17, negrita=True, tono=AMBAR,
              alinear=PP_ALIGN.CENTER)

tarjetas = [
    ("TOTP con anti-replay",
     "RFC 6238, ventana ±30 s y totp_last: un código usado no sirve dos veces."),
    ("10 códigos de recuperación",
     "Guardados como SHA-256, de un solo uso; regenerarlos invalida los anteriores."),
    ("Cambio de clave autenticado",
     "Exige la clave actual y revoca las demás sesiones del usuario."),
    ("Sesiones de servidor",
     "sid aleatorio; en la base solo su SHA-256. Expiran a los 15 min y se revocan."),
]
for indice, (titulo, detalle) in enumerate(tarjetas):
    fila, columna = divmod(indice, 2)
    x = 0.72 + columna * 6.04
    y = 2.55 + fila * 1.72
    caja(s, x, y, 5.85, 1.52, relleno=BLANCO)
    texto(s, x + 0.26, y + 0.2, 5.3, 0.3, titulo, tam=14, negrita=True, tono=VERDE_OSCURO)
    texto(s, x + 0.26, y + 0.62, 5.3, 0.7, detalle, tam=11.3, tono=SUAVE,
          interlineado=1.05)

banda = caja(s, 0.72, 6.1, 11.89, 0.56, relleno=MENTA, borde=MENTA_BORDE)
texto(s, 0.96, 6.22, 11.4, 0.3,
      "El cliente nunca decide el rol: se lee de la base. El sid en claro solo vive en la cookie.",
      tam=12, negrita=True, tono=VERDE_OSCURO)

# ---------------------------------------------------------------- 7. Admin
s = slide_nueva()
encabezado(s, "Fase 4", "Administración, abuso y despliegue verificable",
           7, "Bloque 3 · Persona 3")

vinetas(s, 0.72, 1.72, 5.45, 4.3, [
    "**Rol admin en la base:** un usuario normal recibe 403 en /admin/auditoria.",
    "**Auditoría filtrable:** usuario, evento, IP y rango de fechas, con SQL parametrizado.",
    "**Sin secretos en el panel:** eventos, usuario, IP y fecha; nunca claves ni códigos.",
    "**CAPTCHA tras 3 fallos/IP:** respuesta aritmética solo en memoria del servidor.",
    "**Límite de abuso:** 20 POST sensibles por minuto e IP → 429.",
    "**Docker real:** usuario sin privilegios, login y panel dentro del contenedor.",
], tam=11.5, separacion=8)
pastilla(s, 0.72, 6.22, 2.55, 0.4, "uid=999 · no root", relleno=AMBAR_FONDO,
         tono=AMBAR, borde="E0B46A", tam=10.5)
pastilla(s, 3.4, 6.22, 2.45, 0.4, "build + run reales", relleno=MENTA, tam=10.5)

imagen(s, CAPTURAS / "07-admin-escritorio.png", 6.45, 1.68, 6.16, 4.55)
texto(s, 6.45, 6.35, 6.16, 0.25,
      "Captura real · panel de auditoría · sesión admin_demo",
      tam=8.8, tono=SUAVE)

# ---------------------------------------------------------------- 8. Evidencias
s = slide_nueva()
encabezado(s, "Evidencias", "Resultados reales, no diapositivas aspiracionales",
           8, "Bloque 3 · Persona 3")

metricas = [
    ("35/35", "pruebas correctas", "35 passed in 15.74s"),
    ("6.36:1", "contraste mínimo AA", "umbral: 4.5:1"),
    ("1280/360", "px sin desborde", "claro y oscuro"),
    ("0", "errores de consola", "Chromium headless"),
]
for indice, (dato, etiqueta, detalle) in enumerate(metricas):
    x = 0.72 + indice * 3.03
    caja(s, x, 1.62, 2.82, 1.05, relleno=BLANCO)
    texto(s, x + 0.2, 1.73, 2.4, 0.4, dato, tam=20, negrita=True, tono=VERDE)
    texto(s, x + 0.2, 2.12, 2.45, 0.25, etiqueta, tam=9.8, negrita=True, tono=TINTA)
    texto(s, x + 0.2, 2.37, 2.45, 0.2, detalle, tam=8.5, tono=SUAVE)

miniaturas = [
    (CAPTURAS / "04-tareas-escritorio-oscuro.png", "Modo oscuro persistente"),
    (CAPTURAS / "11-captcha-movil-360.png", "Móvil 360 px · CAPTCHA"),
    (CAPTURAS / "10-captcha-escritorio.png", "CAPTCHA tras 3 fallos"),
]
for indice, (ruta, leyenda) in enumerate(miniaturas):
    x = 0.72 + indice * 4.03
    caja(s, x, 2.88, 3.82, 3.67, relleno=BLANCO)
    imagen(s, ruta, x + 0.16, 3.0, 3.5, 3.05, borde=False)
    texto(s, x + 0.16, 6.18, 3.5, 0.25, leyenda, tam=9.5, negrita=True,
          tono=VERDE_OSCURO, alinear=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 9. Laboratorio
s = slide_nueva()
encabezado(s, "Laboratorio", "Lo ejecutado y lo no ejecutado, sin inventar",
           9, "Bloque 3 · Persona 3")

caja(s, 0.72, 1.68, 5.85, 3.7, relleno=BLANCO)
texto(s, 0.96, 1.86, 5.3, 0.3, "Ejecutado y registrado", tam=14.5, negrita=True, tono=VERDE)
vinetas(s, 0.96, 2.27, 5.3, 2.9, [
    "ss: solo 127.0.0.1:5000 en escucha.",
    "openssl: TLS autofirmado válido un año.",
    "curl: CSP, HSTS, no-store y cookie __Host-.",
    "pip-audit: sin vulnerabilidades conocidas.",
    "SQLite: integrity_check = ok, sin violaciones.",
    "Docker: build, run, login y panel con uid=999.",
], tam=10.6, separacion=5)

caja(s, 6.76, 1.68, 5.85, 3.7, relleno=GRIS, borde="CBD9D5")
texto(s, 7.0, 1.86, 5.3, 0.3, "No ejecutado en este entorno", tam=14.5, negrita=True,
      tono=SUAVE)
vinetas(s, 7.0, 2.27, 5.3, 2.9, [
    "nmap: no instalado.",
    "OWASP ZAP: no instalado.",
    "Wireshark/tcpdump: no disponible o sin permisos.",
    "No se simulan capturas ni salidas de estas herramientas.",
], tam=10.6, tono=SUAVE, separacion=6)

caja(s, 0.72, 5.55, 11.89, 1.12, relleno=AMBAR_FONDO, borde="E0B46A")
texto(s, 0.98, 5.7, 11.35, 0.28, "Hallazgo que no se oculta", tam=12.5, negrita=True,
      tono=AMBAR)
texto(s, 0.98, 6.0, 11.35, 0.58,
      "En NTFS/WSL los chmod no se reflejan y stat muestra 777. En POSIX, la prueba confirma "
      "0600 para claves y 0700 para instance/. Para producción: ext4, ACLs o un gestor de secretos.",
      tam=10.6, tono="4A3300", interlineado=1.05)

# ---------------------------------------------------------------- 10. Cierre
s = slide_nueva()
encabezado(s, "Cierre", "Seguridad demostrable, límites declarados",
           10, "Bloque 1 · Persona 1")

texto(s, 0.72, 1.7, 7.1, 0.3, "Tres aprendizajes", tam=14, negrita=True, tono=VERDE)
aprendizajes = [
    ("Defensa en capas", "El hash no evita el robo de sesión; el CSRF no evita el XSS."),
    ("Probar es medir", "35 pruebas, navegador real, base inspeccionada y contenedor."),
    ("Declarar límites", "TLS autofirmado, servidor de desarrollo, estado en memoria y correo simulado."),
]
for indice, (titulo, detalle) in enumerate(aprendizajes):
    y = 2.12 + indice * 1.32
    circulo = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.72), Inches(y), Inches(0.48),
                                 Inches(0.48))
    circulo.fill.solid()
    circulo.fill.fore_color.rgb = color(VERDE)
    circulo.line.fill.background()
    circulo.shadow.inherit = False
    texto(s, 0.72, y + 0.1, 0.48, 0.25, str(indice + 1), tam=12, negrita=True,
          tono=BLANCO, alinear=PP_ALIGN.CENTER)
    texto(s, 1.38, y - 0.02, 6.2, 0.3, titulo, tam=13.5, negrita=True, tono=VERDE_OSCURO)
    texto(s, 1.38, y + 0.32, 6.3, 0.6, detalle, tam=10.8, tono=SUAVE, interlineado=1.05)

caja(s, 8.15, 1.68, 4.46, 4.35, relleno=MENTA, borde=MENTA_BORDE)
texto(s, 8.42, 1.9, 3.9, 0.3, "Trabajo futuro", tam=14, negrita=True, tono=VERDE)
vinetas(s, 8.42, 2.32, 3.92, 3.4, [
    "PostgreSQL, Gunicorn y proxy TLS real.",
    "Redis para límites, CAPTCHA y sesiones.",
    "WebAuthn/passkeys y claves en KMS/HSM.",
    "SAST/DAST y monitorización en CI.",
    "Correo real y notificación de accesos.",
], tam=10.6, separacion=6)

banda = caja(s, 0.72, 5.9, 11.89, 0.82, relleno=VERDE_OSCURO, borde=None)
texto(s, 1.0, 6.04, 8.6, 0.4,
      "La seguridad no es una función: es una propiedad del sistema.",
      tam=15, negrita=True, tono=BLANCO)
texto(s, 9.8, 6.06, 2.5, 0.35, "Gracias · ¿preguntas?", tam=12, negrita=True,
      tono="F2C078", alinear=PP_ALIGN.RIGHT)

prs.save(SALIDA)
print(f"PPTX: {SALIDA}")
print(f"Diapositivas: {len(prs.slides)}")
