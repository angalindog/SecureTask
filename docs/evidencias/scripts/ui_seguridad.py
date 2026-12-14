"""Flujos de seguridad ejecutados en Chromium real, sin capturas de secretos."""
import os
import re
import sqlite3
import time
from pathlib import Path

import pyotp
from cryptography.fernet import Fernet
from playwright.sync_api import sync_playwright

BASE = os.environ.get("SECURETASK_URL", "https://127.0.0.1:5000")
CLAVE = os.environ.get("SECURETASK_PASS", "ClaveSegura123!")
NUEVA = os.environ.get("SECURETASK_NEW_PASS", "NuevaClaveSegura789!")
RAIZ = Path(__file__).resolve().parents[3]


def codigo_fresco(usuario):
    """Genera un TOTP posterior al último paso usado y dentro de la ventana."""
    con = sqlite3.connect(RAIZ / "instance/database.db")
    totp, ultimo = con.execute(
        "SELECT totp, totp_last FROM users WHERE username=?", (usuario,)).fetchone()
    con.close()
    secreto = Fernet((RAIZ / "instance/data.key").read_bytes()).decrypt(
        totp.encode()).decode()
    paso = max(int(time.time()) // 30,
               (ultimo if ultimo is not None else -1) + 1)
    while int(time.time()) // 30 < paso - 1:
        time.sleep(1)
    return pyotp.TOTP(secreto).at(paso * 30)



def entrar(pagina, usuario, clave):
    pagina.goto(BASE + "/", wait_until="networkidle")
    # Si la IP ya acumuló fallos, el formulario exige el reto aritmético.
    if pagina.locator("#captcha").count():
        texto = pagina.locator(".captcha label").inner_text()
        a, b = map(int, re.search(r"(\d+) \+ (\d+)", texto).groups())
        pagina.fill("#captcha", str(a + b))
    pagina.fill("#username", usuario)
    pagina.fill("#password", clave)
    with pagina.expect_navigation():
        pagina.click('button[type="submit"]')


def salir(pagina):
    with pagina.expect_navigation():
        pagina.click('header button:has-text("Salir")')


with sync_playwright() as p:
    navegador = p.chromium.launch(headless=True)
    contexto = navegador.new_context(ignore_https_errors=True,
                                     viewport={"width": 1280, "height": 900})
    pagina = contexto.new_page()

    # 1. Activar 2FA desde la cuenta y guardar los códigos mostrados una vez.
    entrar(pagina, "ana_ui", CLAVE)
    pagina.goto(BASE + "/2fa/activar", wait_until="networkidle")
    secreto = pagina.locator("code").first.inner_text()
    codigo_activacion = pyotp.TOTP(secreto).now()
    pagina.fill("#code", codigo_activacion)
    with pagina.expect_navigation():
        pagina.click('button:has-text("Verificar")')
    codigos = pagina.locator(".codes code").all_inner_texts()
    assert len(codigos) == 10, codigos
    print("navegador 2FA: activación correcta y 10 códigos de recuperación mostrados")

    # 2. Salir, entrar con contraseña + TOTP y comprobar el anti-replay.
    salir(pagina)
    entrar(pagina, "ana_ui", CLAVE)
    assert pagina.url.endswith("/2fa")
    pagina.fill("#code", codigo_activacion)
    with pagina.expect_navigation():
        pagina.click('button:has-text("Verificar")')
    assert "Código incorrecto" in pagina.locator(".flash-error").inner_text()
    print("navegador 2FA: el mismo código TOTP reutilizado fue rechazado")
    codigo_siguiente = pyotp.TOTP(secreto).at(time.time() + 30)
    pagina.fill("#code", codigo_siguiente)
    with pagina.expect_navigation():
        pagina.click('button:has-text("Verificar")')
    assert pagina.url.endswith("/tareas")
    print("navegador 2FA: el código del paso siguiente permitió entrar")

    # 3. Entrar con un código de recuperación y verificar que no se reutiliza.
    salir(pagina)
    entrar(pagina, "ana_ui", CLAVE)
    pagina.fill("#code", codigos[0])
    with pagina.expect_navigation():
        pagina.click('button:has-text("Verificar")')
    assert pagina.url.endswith("/tareas")
    print("navegador 2FA: código de recuperación aceptado")
    salir(pagina)
    entrar(pagina, "ana_ui", CLAVE)
    pagina.fill("#code", codigos[0])
    with pagina.expect_navigation():
        pagina.click('button:has-text("Verificar")')
    assert "Código incorrecto" in pagina.locator(".flash-error").inner_text()
    print("navegador 2FA: el código de recuperación ya usado fue rechazado")
    pagina.fill("#code", codigos[1])
    with pagina.expect_navigation():
        pagina.click('button:has-text("Verificar")')
    assert pagina.url.endswith("/tareas")

    # 4. Cambio de contraseña autenticado desde la interfaz.
    pagina.goto(BASE + "/cuenta", wait_until="networkidle")
    pagina.fill("#clave-actual", CLAVE)
    pagina.fill("#clave-nueva", NUEVA)
    pagina.fill("#clave-confirmar", NUEVA)
    with pagina.expect_navigation():
        pagina.click('button:has-text("Cambiar contraseña")')
    assert "Contraseña actualizada" in pagina.locator(".flash-success").inner_text()
    print("navegador cuenta: cambio de contraseña autenticado correcto")
    salir(pagina)
    entrar(pagina, "ana_ui", CLAVE)
    assert "Credenciales inválidas" in pagina.locator(".flash-error").inner_text()
    entrar(pagina, "ana_ui", NUEVA)
    en_2fa = pagina.url.endswith("/2fa")
    if not en_2fa:
        print("DIAGNÓSTICO tras clave nueva:", pagina.url,
              pagina.locator("body").inner_text()[:400])
    assert en_2fa
    pagina.fill("#code", codigo_fresco("ana_ui"))
    with pagina.expect_navigation():
        pagina.click('button:has-text("Verificar")')
    if not pagina.url.endswith("/tareas"):
        print("DIAGNÓSTICO tras TOTP:", pagina.url,
              pagina.locator("body").inner_text()[:400])
    assert pagina.url.endswith("/tareas")
    print("navegador cuenta: la clave anterior falla y la nueva funciona")

    # 5. CAPTCHA después de tres fallos, con un usuario desechable.
    otro = navegador.new_context(ignore_https_errors=True,
                                 viewport={"width": 1280, "height": 900})
    p2 = otro.new_page()
    p2.goto(BASE + "/registro", wait_until="networkidle")
    p2.fill("#username", "captcha_ui")
    p2.fill("#password", CLAVE)
    with p2.expect_navigation():
        p2.click('button[type="submit"]')
    assert p2.url.rstrip("/").endswith(BASE)
    for i in range(3):
        p2.fill("#username", "captcha_ui")
        p2.fill("#password", "mala")
        with p2.expect_navigation():
            p2.click('button[type="submit"]')
        print(f"CAPTCHA iter {i}: captcha={p2.locator('#captcha').count()}",
              p2.locator(".flash").all_inner_texts())
    pregunta = p2.locator(".captcha label").inner_text()
    a, b = map(int, re.search(r"(\d+) \+ (\d+)", pregunta).groups())
    print("navegador CAPTCHA: mostrado tras 3 fallos")
    p2.fill("#username", "captcha_ui")
    p2.fill("#password", CLAVE)
    p2.fill("#captcha", str(a + b))
    with p2.expect_navigation():
        p2.click('button[type="submit"]')
    assert p2.url.endswith("/tareas")
    print("navegador CAPTCHA: resuelto y login correcto")

    navegador.close()
