"""Prueba visual y de navegador real con Chromium headless.

Comprueba formularios, fortaleza/visibilidad de clave, panel, filtros, modo
oscuro persistente, responsive a 360 px, teclado y contraste AA. Genera
capturas reales en docs/evidencias/capturas/.
"""
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("SECURETASK_URL", "https://127.0.0.1:5000")
RAIZ = Path(__file__).resolve().parents[3]
CAPTURAS = RAIZ / "docs/evidencias/capturas"
CAPTURAS.mkdir(parents=True, exist_ok=True)
USUARIO = os.environ.get("SECURETASK_USER", "ana_ui")
CLAVE = os.environ.get("SECURETASK_PASS", "ClaveSegura123!")
ADMIN = os.environ.get("SECURETASK_ADMIN", "admin_demo")
ADMIN_CLAVE = os.environ.get("SECURETASK_ADMIN_PASS", "AdminSegura123!")


def sin_desborde(pagina, etiqueta):
    datos = pagina.evaluate("""() => ({
        scroll: document.documentElement.scrollWidth,
        ancho: window.innerWidth,
        botones: [...document.querySelectorAll('button, a.button, input, select, textarea')]
            .filter(e => e.offsetParent !== null)
            .map(e => ({texto: (e.innerText || e.name || e.id || '').slice(0, 40),
                        ancho: e.getBoundingClientRect().width}))
            .filter(x => x.ancho < 32)
    })""")
    assert datos["scroll"] <= datos["ancho"] + 1, f"Desborde horizontal en {etiqueta}: {datos}"
    assert not datos["botones"], f"Objetivos táctiles pequeños en {etiqueta}: {datos['botones']}"
    print(f"responsive {etiqueta}: {datos['scroll']}px <= {datos['ancho']}px, sin desborde")


def contraste(pagina, etiqueta):
    pares = pagina.evaluate("""() => {
      const rgb = (s) => {
        const m = s.match(/[\\d.]+/g);
        return m ? m.slice(0, 3).map(Number) : [0, 0, 0];
      };
      const lum = (c) => {
        const v = c.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
      };
      const ratio = (a, b) => {
        const l1 = lum(rgb(a)), l2 = lum(rgb(b));
        return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      };
      const fundo = (el) => {
        let n = el;
        while (n) {
          const bg = getComputedStyle(n).backgroundColor;
          if (bg && !bg.includes('rgba(0, 0, 0, 0)') && !bg.endsWith(', 0)')) return bg;
          n = n.parentElement;
        }
        return getComputedStyle(document.body).backgroundColor;
      };
      const selectores = [
        ['texto', 'body'],
        ['enlace', 'main a'],
        ['texto secundario', '.hint'],
        ['botón primario', '.button-primary'],
        ['botón cabecera', '[data-theme-toggle]'],
        ['badge pendiente', '.badge-pendiente'],
        ['badge en progreso', '.badge-en_progreso'],
        ['badge completada', '.badge-completada'],
        ['prioridad alta', '.priority-alta'],
        ['prioridad media', '.priority-media'],
        ['prioridad baja', '.priority-baja'],
        ['vencida', '.overdue-text'],
        ['flash éxito', '.flash-success'],
        ['flash error', '.flash-error']
      ];
      return selectores.map(([nombre, sel]) => {
        const el = document.querySelector(sel);
        if (!el) return {nombre, ratio: null};
        const cs = getComputedStyle(el);
        return {nombre, ratio: +ratio(cs.color, fundo(el)).toFixed(2),
                color: cs.color, fondo: fundo(el)};
      });
    }""")
    fallos = []
    for par in pares:
        if par["ratio"] is None:
            continue
        print(f"contraste {etiqueta} · {par['nombre']}: {par['ratio']}:1")
        if par["ratio"] < 4.5:
            fallos.append(par)
    assert not fallos, f"Contraste AA insuficiente en {etiqueta}: {fallos}"


with sync_playwright() as p:
    navegador = p.chromium.launch(headless=True)
    contexto = navegador.new_context(
        ignore_https_errors=True, viewport={"width": 1280, "height": 900},
        locale="es-ES", color_scheme="light")
    errores_consola = []
    pagina = contexto.new_page()
    pagina.on("console", lambda msg: errores_consola.append(msg.text)
              if msg.type == "error" else None)
    pagina.on("pageerror", lambda err: errores_consola.append(str(err)))

    # 1. Registro, fortaleza, mostrar/ocultar y mensaje de éxito.
    pagina.goto(BASE + "/registro", wait_until="networkidle")
    assert pagina.locator("html").get_attribute("lang") == "es"
    sin_desborde(pagina, "registro escritorio 1280")
    pagina.fill("#username", USUARIO)
    pagina.fill("#password", "corta")
    assert "Muy débil" in pagina.locator("[data-strength-text]").inner_text()
    pagina.fill("#password", CLAVE)
    assert "Fuerte" in pagina.locator("[data-strength-text]").inner_text()
    pagina.click('[data-toggle-password][data-target="password"]')
    assert pagina.locator("#password").get_attribute("type") == "text"
    assert pagina.locator('[data-toggle-password][data-target="password"]').get_attribute("aria-pressed") == "true"
    pagina.click('[data-toggle-password][data-target="password"]')
    assert pagina.locator("#password").get_attribute("type") == "password"
    pagina.screenshot(path=str(CAPTURAS / "01-registro-escritorio.png"), full_page=True)

    # 2. Responsive real 360 px antes de enviar.
    pagina.set_viewport_size({"width": 360, "height": 800})
    pagina.wait_for_timeout(100)
    sin_desborde(pagina, "registro móvil 360")
    pagina.screenshot(path=str(CAPTURAS / "02-registro-movil-360.png"), full_page=True)
    pagina.set_viewport_size({"width": 1280, "height": 900})

    pagina.click('button[type="submit"]')
    pagina.wait_for_url("**/")
    assert "Cuenta creada" in pagina.locator(".flash-success").inner_text()
    assert pagina.locator(".flash-success").get_attribute("role") == "status"

    # 3. Error diferenciado.
    pagina.fill("#username", USUARIO)
    pagina.fill("#password", "clave-incorrecta")
    pagina.click('button[type="submit"]')
    pagina.wait_for_load_state("networkidle")
    assert "Credenciales inválidas" in pagina.locator(".flash-error").inner_text()
    assert pagina.locator(".flash-error").get_attribute("role") == "alert"

    # 4. Login correcto y panel con tareas y metadatos.
    pagina.fill("#username", USUARIO)
    pagina.fill("#password", CLAVE)
    pagina.click('button[type="submit"]')
    pagina.wait_for_url("**/tareas")
    assert pagina.locator("h1").inner_text() == "Mis tareas"
    sin_desborde(pagina, "tareas vacío")

    tareas = [
        ("Preparar exposición", "Ensayo de 5 minutos y diapositivas", "pendiente", "alta", "2026-12-18"),
        ("Comprar café", "Para la reunión del equipo", "en_progreso", "media", "2026-12-15"),
        ("Entregar informe", "Subir el PDF final", "completada", "baja", "2026-12-10"),
        ("Pagar matrícula", "Trámite vencido del laboratorio", "pendiente", "alta", "2026-12-01"),
    ]
    for titulo, cuerpo, estado, prioridad, fecha in tareas:
        if pagina.locator("details.create-panel[open]").count() == 0:
            pagina.click("details.create-panel summary")
        pagina.fill("#title", titulo)
        pagina.fill("#body", cuerpo)
        pagina.select_option("#status", estado)
        pagina.select_option("#priority", prioridad)
        pagina.fill("#due_date", fecha)
        pagina.click('button:has-text("Crear tarea")')
        pagina.wait_for_load_state("networkidle")
        assert pagina.locator(".flash-success").count() == 1
    assert pagina.locator(".task-card").count() == 4
    assert pagina.locator(".badge-en_progreso").count() == 1
    assert pagina.locator(".badge-completada").count() == 1
    assert pagina.locator(".priority-alta").count() == 2
    assert pagina.locator(".overdue-text").count() == 1
    sin_desborde(pagina, "tareas con datos")
    contraste(pagina, "modo claro")
    pagina.screenshot(path=str(CAPTURAS / "03-tareas-escritorio-claro.png"), full_page=True)

    # 5. Búsqueda y filtros desde la interfaz.
    pagina.fill("#q", "café")
    pagina.select_option("#filtro-estado", "en_progreso")
    pagina.select_option("#filtro-prioridad", "media")
    pagina.click('button:has-text("Filtrar")')
    pagina.wait_for_load_state("networkidle")
    assert pagina.locator(".task-card").count() == 1
    assert "Comprar café" in pagina.locator(".task-card").inner_text()
    print("filtros UI: 1 de 4 tareas (búsqueda + estado + prioridad)")

    # 6. Modo oscuro y persistencia tras recargar.
    pagina.goto(BASE + "/tareas", wait_until="networkidle")
    pagina.click("[data-theme-toggle]")
    assert pagina.locator("html").get_attribute("data-theme") == "dark"
    pagina.reload(wait_until="networkidle")
    assert pagina.locator("html").get_attribute("data-theme") == "dark"
    assert pagina.locator("[data-theme-toggle]").inner_text() == "Modo claro"
    sin_desborde(pagina, "tareas modo oscuro")
    contraste(pagina, "modo oscuro")
    pagina.screenshot(path=str(CAPTURAS / "04-tareas-escritorio-oscuro.png"), full_page=True)

    # 7. Cuenta y sesiones en modo claro.
    pagina.click("[data-theme-toggle]")
    assert pagina.locator("html").get_attribute("data-theme") == "light"
    pagina.goto(BASE + "/cuenta", wait_until="networkidle")
    assert "Cambiar contraseña" in pagina.locator("main").inner_text()
    assert "Sesiones abiertas" in pagina.locator("main").inner_text()
    sin_desborde(pagina, "cuenta")
    contraste(pagina, "modo claro")
    pagina.screenshot(path=str(CAPTURAS / "05-cuenta-escritorio.png"), full_page=True)

    # 8. Navegación por teclado: skip link y foco visible.
    pagina.goto(BASE + "/tareas", wait_until="networkidle")
    pagina.keyboard.press("Tab")
    enfocado = pagina.evaluate("document.activeElement.className")
    assert "skip-link" in enfocado, f"El primer Tab no llegó al skip link: {enfocado}"
    pagina.keyboard.press("Enter")
    assert pagina.evaluate("document.activeElement.id") == "contenido"
    print("teclado: primer Tab = saltar al contenido; Enter enfoca main#contenido")

    # 9. Responsive a 360 px en el panel con tareas.
    pagina.set_viewport_size({"width": 360, "height": 800})
    pagina.wait_for_timeout(120)
    sin_desborde(pagina, "tareas móvil 360")
    pagina.screenshot(path=str(CAPTURAS / "06-tareas-movil-360.png"), full_page=True)

    # 10. Panel de administración real (otra sesión).
    admin_ctx = navegador.new_context(ignore_https_errors=True,
                                      viewport={"width": 1280, "height": 900},
                                      color_scheme="light")
    admin = admin_ctx.new_page()
    admin.goto(BASE + "/", wait_until="networkidle")
    admin.fill("#username", ADMIN)
    admin.fill("#password", ADMIN_CLAVE)
    admin.click('button[type="submit"]')
    admin.wait_for_url("**/tareas")
    admin.goto(BASE + "/admin/auditoria", wait_until="networkidle")
    assert admin.locator("h1").inner_text() == "Panel de auditoría"
    assert "login_ok" in admin.locator("main").inner_text()
    sin_desborde(admin, "administración")
    admin.screenshot(path=str(CAPTURAS / "07-admin-escritorio.png"), full_page=True)

    assert not errores_consola, f"Errores de consola: {errores_consola}"
    print("consola del navegador: sin errores")
    navegador.close()
