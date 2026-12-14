"""Capturas adicionales: login, segundo factor y CAPTCHA real."""
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("SECURETASK_URL", "https://127.0.0.1:5000")
RAIZ = Path(__file__).resolve().parents[3]
CAPTURAS = RAIZ / "docs/evidencias/capturas"


def sin_desborde(pagina, etiqueta):
    datos = pagina.evaluate("() => ({scroll: document.documentElement.scrollWidth, ancho: window.innerWidth})")
    assert datos["scroll"] <= datos["ancho"] + 1, (etiqueta, datos)
    print(f"responsive {etiqueta}: {datos['scroll']}px <= {datos['ancho']}px")


with sync_playwright() as p:
    navegador = p.chromium.launch(headless=True)

    # 1. Pantalla de ingreso limpia.
    ctx = navegador.new_context(ignore_https_errors=True, viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.goto(BASE + "/", wait_until="networkidle")
    assert pg.locator("h1").inner_text() == "Ingresar"
    sin_desborde(pg, "ingreso 1280")
    pg.screenshot(path=str(CAPTURAS / "08-ingreso-escritorio.png"), full_page=True)
    ctx.close()

    # 2. Segundo factor (sin mostrar ni introducir secretos).
    ctx = navegador.new_context(ignore_https_errors=True, viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.goto(BASE + "/", wait_until="networkidle")
    pg.fill("#username", "ana_ui")
    pg.fill("#password", "NuevaClaveSegura789!")
    with pg.expect_navigation():
        pg.click('button[type="submit"]')
    assert pg.url.endswith("/2fa")
    assert pg.locator("h1").inner_text() == "Segundo factor"
    sin_desborde(pg, "segundo factor 1280")
    pg.screenshot(path=str(CAPTURAS / "09-segundo-factor.png"), full_page=True)
    ctx.close()

    # 3. CAPTCHA después de tres fallos reales.
    ctx = navegador.new_context(ignore_https_errors=True, viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.goto(BASE + "/registro", wait_until="networkidle")
    pg.fill("#username", "captcha_foto")
    pg.fill("#password", "ClaveSegura123!")
    with pg.expect_navigation():
        pg.click('button[type="submit"]')
    for _ in range(3):
        pg.fill("#username", "captcha_foto")
        pg.fill("#password", "mala")
        with pg.expect_navigation():
            pg.click('button[type="submit"]')
    assert pg.locator("#captcha").count() == 1
    texto = pg.locator(".captcha label").inner_text()
    print("captcha mostrado:", texto)
    sin_desborde(pg, "captcha 1280")
    pg.screenshot(path=str(CAPTURAS / "10-captcha-escritorio.png"), full_page=True)
    pg.set_viewport_size({"width": 360, "height": 800})
    pg.wait_for_timeout(120)
    sin_desborde(pg, "captcha móvil 360")
    pg.screenshot(path=str(CAPTURAS / "11-captcha-movil-360.png"), full_page=True)
    ctx.close()
    navegador.close()
