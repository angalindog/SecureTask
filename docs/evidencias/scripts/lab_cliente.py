"""Cliente de laboratorio para SecureTask (solo contra nuestro propio contenedor).

Se ejecuta dentro de la red de Docker del laboratorio, con la misma imagen de la app:

    docker run --rm --network seclab -v "$PWD/docs/evidencias/scripts:/lab:ro" \
        securetask:lab python /lab/lab_cliente.py <modo>

Modos:
    poblar         crea dos usuarios de prueba (ana_lab y beto_lab) con algunas tareas
    login          un ingreso normal de beto_lab (se usa durante la captura de tráfico)
    ataques        pruebas manuales: inyección SQL, CSRF, IDOR, XSS y panel de administración
    fuerza_bruta   diccionario contra ana_lab, resolviendo el CAPTCHA de forma automática
    rafaga         25 POST seguidos al login para comprobar el límite por IP (429)
"""
import html
import http.cookiejar
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://securetask:5000"
USUARIOS = {
    "ana_lab": "Ana-Lab-Diciembre-2026",
    "beto_lab": "Beto-Lab-Diciembre-2026",
}

# El certificado del laboratorio es autofirmado: el cliente no lo valida.
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


class Navegador:
    """Un cliente con sus propias cookies, como una pestaña de navegador."""

    def __init__(self):
        self.cookies = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=CTX),
            urllib.request.HTTPCookieProcessor(self.cookies),
        )

    def pedir(self, ruta, datos=None):
        cuerpo = urllib.parse.urlencode(datos).encode() if datos is not None else None
        try:
            with self.op.open(BASE + ruta, data=cuerpo, timeout=15) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")

    def csrf(self, ruta):
        _, pagina = self.pedir(ruta)
        m = re.search(r'name="csrf" value="([^"]+)"', pagina)
        return (m.group(1) if m else ""), pagina

    def ingresar(self, usuario, clave):
        token, _ = self.csrf("/")
        return self.pedir("/", {"csrf": token, "username": usuario, "password": clave})


def mensaje(pagina):
    """Primer aviso de la página, sin etiquetas."""
    m = re.search(r'class="flash[^"]*"[^>]*>(.*?)</div>', pagina, re.S)
    if not m:
        return ""
    texto = re.sub(r"<[^>]+>", " ", m.group(1))
    return " ".join(html.unescape(texto).split())


def poblar():
    for usuario, clave in USUARIOS.items():
        n = Navegador()
        token, _ = n.csrf("/registro")
        estado, pagina = n.pedir("/registro", {"csrf": token, "username": usuario,
                                               "password": clave})
        print(f"registro {usuario}: {estado} {mensaje(pagina)}")
        estado, pagina = n.ingresar(usuario, clave)
        print(f"  ingreso {usuario}: {estado} {'(ve sus tareas)' if 'Mis tareas' in pagina else mensaje(pagina)}")
        tareas = {
            "ana_lab": [("Pagar la matrícula", "Antes del viernes"),
                        ("Revisar notas del parcial", "Cripto y Paralela")],
            "beto_lab": [("Comprar regalo de cumpleaños", "Para mi hermana")],
        }[usuario]
        for titulo, cuerpo in tareas:
            token, _ = n.csrf("/tareas")
            estado, pagina = n.pedir("/tareas", {"csrf": token, "title": titulo,
                                                 "body": cuerpo, "status": "pendiente",
                                                 "priority": "media", "due_date": ""})
            print(f"  tarea '{titulo}': {estado} {mensaje(pagina)}")


def login():
    n = Navegador()
    estado, pagina = n.ingresar("beto_lab", USUARIOS["beto_lab"])
    print("ingreso de beto_lab:", estado, "(ve sus tareas)" if "Mis tareas" in pagina
          else mensaje(pagina))


def ataques():
    print("1) Inyección SQL en el login")
    n = Navegador()
    carga = "ana_lab' OR '1'='1' --"
    estado, pagina = n.ingresar(carga, "cualquiera")
    print(f"   usuario = {carga!r} -> {estado}, {mensaje(pagina)!r}")

    beto = Navegador()
    beto.ingresar("beto_lab", USUARIOS["beto_lab"])

    print("2) CSRF: crear una tarea sin token")
    estado, _ = beto.pedir("/tareas", {"title": "falsa", "body": "", "status": "pendiente",
                                       "priority": "media", "due_date": ""})
    print(f"   POST /tareas sin csrf -> {estado}")

    print("3) IDOR: beto_lab recorre los ids de tareas")
    for tid in range(1, 5):
        estado, _ = beto.pedir(f"/tareas/{tid}/editar")
        print(f"   GET /tareas/{tid}/editar -> {estado}")

    print("4) XSS almacenado en el título de una tarea")
    token, _ = beto.csrf("/tareas")
    carga = "<script>alert('xss')</script>"
    beto.pedir("/tareas", {"csrf": token, "title": carga, "body": "<img src=x onerror=alert(1)>",
                           "status": "pendiente", "priority": "baja", "due_date": ""})
    _, pagina = beto.pedir("/tareas")
    print(f"   aparece sin escapar: {carga in pagina}; aparece escapado: "
          f"{html.escape(carga, quote=False) in pagina or '&lt;script&gt;' in pagina}")

    print("5) Panel de administración con un usuario normal")
    estado, _ = beto.pedir("/admin/auditoria")
    print(f"   GET /admin/auditoria -> {estado}")


def fuerza_bruta():
    diccionario = ["123456789012", "contraseña123", "ana_lab2026!", "Ana-Lab-2025",
                   "Diciembre2026", "ana_lab_ana_lab", "SecureTask2026",
                   USUARIOS["ana_lab"]]  # la clave real va de última
    n = Navegador()
    token, pagina = n.csrf("/")
    for i, clave in enumerate(diccionario, 1):
        datos = {"csrf": token, "username": "ana_lab", "password": clave}
        reto = re.search(r"¿Cuánto es (\d+) \+ (\d+)\?", pagina)
        if reto:
            # El CAPTCHA aritmético viene en texto: un script lo resuelve sin ayuda.
            datos["captcha"] = str(int(reto.group(1)) + int(reto.group(2)))
        estado, pagina = n.pedir("/", datos)
        entro = "Mis tareas" in pagina
        nota = "CAPTCHA resuelto" if reto else ""
        print(f"   intento {i}: {clave:<24} -> {estado} {'ENTRÓ' if entro else mensaje(pagina)} "
              f"{nota}".rstrip())
        token, _ = (re.search(r'name="csrf" value="([^"]+)"', pagina).group(1), None) \
            if 'name="csrf"' in pagina else n.csrf("/")


def rafaga():
    n = Navegador()
    token, _ = n.csrf("/")
    primero = None
    for i in range(1, 26):
        estado, _ = n.pedir("/", {"csrf": token, "username": "nadie", "password": "x" * 12,
                                  "captcha": "0"})
        if estado == 429 and primero is None:
            primero = i
    print(f"   25 POST al login en {time.strftime('%H:%M:%S')}: primer 429 en el intento {primero}")


if __name__ == "__main__":
    {"poblar": poblar, "login": login, "ataques": ataques,
     "fuerza_bruta": fuerza_bruta, "rafaga": rafaga}[sys.argv[1]]()
