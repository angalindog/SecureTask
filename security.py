"""Utilidades de seguridad reutilizables por la aplicación.

Se mantienen separadas de app.py para que sean fáciles de explicar:
- creación/permisos de claves,
- token CSRF,
- decorador de sesión iniciada,
- cabeceras HTTP.
"""
import hmac
import os
import secrets
from functools import wraps
from pathlib import Path

from cryptography.fernet import Fernet
from flask import abort, redirect, request, session, url_for


def load_key(folder, name):
    """Lee una clave de instance/ o la crea con permisos privados.

    La carpeta instance/ nunca se versiona. En Linux se fuerza 0700 para la
    carpeta y 0600 para el archivo; así otros usuarios del equipo no leen las
    claves ni la base de datos.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(folder, 0o700)
    except OSError:
        pass

    path = folder / name
    if not path.exists():
        # O_EXCL evita que dos procesos creen la clave a la vez (condición de carrera).
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as archivo:
                archivo.write(Fernet.generate_key())
        except FileExistsError:
            pass  # otro proceso ganó la carrera; se lee la clave existente
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path.read_bytes()


def csrf_token():
    """Devuelve el token CSRF de la sesión (lo crea si no existe)."""
    return session.setdefault("csrf", secrets.token_urlsafe(32))


def check_csrf():
    """Rechaza cualquier POST sin token CSRF válido (RNF03)."""
    if request.method != "POST":
        return None
    enviado = request.form.get("csrf", "")
    esperado = session.get("csrf", "")
    # compare_digest evita filtrar información por tiempos de comparación.
    if not esperado or not hmac.compare_digest(enviado, esperado):
        abort(400)
    return None


def login_required(view):
    """Exige una sesión autenticada; la validez real la revisa app.py."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "uid" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def headers(resp):
    """Cabeceras de seguridad para todas las respuestas (RNF05)."""
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; "
        "script-src 'self'; object-src 'none'; base-uri 'self'; "
        "frame-ancestors 'none'; form-action 'self'"
    )
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Strict-Transport-Security"] = "max-age=31536000"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    resp.headers["Cache-Control"] = "no-store"
    # Hallazgo del laboratorio (ZAP): aislar la página de otros orígenes.
    resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    resp.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
    return resp
