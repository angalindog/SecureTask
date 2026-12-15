"""SecureTask: gestor de tareas personales con controles de seguridad.

Código didáctico del proyecto de Criptografía y Seguridad de la Información.
Cada control importante tiene un comentario y una prueba en tests/.
"""
import hashlib
import hmac
import logging
import os
import re
import secrets
import sqlite3
import time
from datetime import date, datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

import click
import pyotp
import segno
from cryptography.fernet import Fernet, InvalidToken
from itsdangerous import BadSignature, URLSafeTimedSerializer
from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.serving import WSGIRequestHandler

from security import (check_csrf, csrf_token, headers, load_key,
                      login_required)

# ---------------------------------------------------------------------------
# Configuración y claves
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config.update(
    # session.key firma la cookie; data.key cifra los datos. Son claves distintas.
    SECRET_KEY=load_key(app.instance_path, "session.key"),
    DB=f"{app.instance_path}/database.db",
    SESSION_COOKIE_NAME="__Host-st_session",
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Strict",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=15),
    MAX_CONTENT_LENGTH=16 * 1024,
)

# Directorio privado y log de auditoría sin secretos.
Path(app.instance_path).mkdir(parents=True, exist_ok=True)
RUTA_LOG = Path(app.instance_path) / "audit.log"
RUTA_LOG.touch(exist_ok=True)
try:
    RUTA_LOG.chmod(0o600)
except OSError:
    pass
logging.basicConfig(filename=str(RUTA_LOG), level=logging.INFO,
                    format="%(asctime)s %(message)s")

cipher = Fernet(load_key(app.instance_path, "data.key"))
app.before_request(check_csrf)          # RNF03: todo POST exige CSRF
app.after_request(headers)              # RNF05: cabeceras en cada respuesta
app.jinja_env.globals["csrf_token"] = csrf_token

DUMMY = generate_password_hash("relleno-para-igualar-tiempos")
ESTADOS = {"pendiente": "Pendiente", "en_progreso": "En progreso",
           "completada": "Completada"}
PRIORIDADES = {"baja": "Baja", "media": "Media", "alta": "Alta"}
SESION_SEGUNDOS = 15 * 60      # RNF05: 15 minutos de inactividad
PRE_2FA_SEGUNDOS = 5 * 60      # el paso previo al 2FA caduca en 5 minutos
CAPTCHA_SEGUNDOS = 5 * 60
CAPTCHA_FALLOS = 3             # tras 3 fallos por IP se pide CAPTCHA

# Estructuras en memoria. Se documenta que se reinician con el proceso.
hits = {}                      # rate limit por IP (RNF04)
captchas = {}                  # nonce -> (respuesta, expira, ip); nunca en cookie
signer = URLSafeTimedSerializer(app.config["SECRET_KEY"], salt="reset")


# ---------------------------------------------------------------------------
# Base de datos y auditoría
# ---------------------------------------------------------------------------
def db():
    """Conexión SQLite por petición, con claves foráneas activas."""
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DB"], isolation_level=None)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close(_):
    if "db" in g:
        g.pop("db").close()


def init_db():
    """Crea el esquema y migra bases de datos creadas con la versión inicial."""
    with app.app_context():
        d = db()
        d.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY,
          username TEXT UNIQUE NOT NULL,
          password TEXT NOT NULL,
          totp TEXT,
          totp_last INTEGER DEFAULT -1,
          fails INTEGER DEFAULT 0,
          locked REAL DEFAULT 0,
          role TEXT NOT NULL DEFAULT 'user'
        );
        CREATE TABLE IF NOT EXISTS tasks(
          id INTEGER PRIMARY KEY,
          user_id INTEGER NOT NULL REFERENCES users(id),
          title TEXT NOT NULL,
          body TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'pendiente',
          priority TEXT NOT NULL DEFAULT 'media',
          due_date TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP,
          updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS audit(
          id INTEGER PRIMARY KEY,
          at TEXT DEFAULT CURRENT_TIMESTAMP,
          user_id INTEGER,
          ip TEXT,
          event TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions(
          id TEXT PRIMARY KEY,
          user_id INTEGER NOT NULL REFERENCES users(id),
          created REAL NOT NULL,
          last_seen REAL NOT NULL,
          ip TEXT,
          user_agent TEXT,
          revoked INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS recovery_codes(
          id INTEGER PRIMARY KEY,
          user_id INTEGER NOT NULL REFERENCES users(id),
          code_hash TEXT NOT NULL,
          used INTEGER NOT NULL DEFAULT 0,
          created TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS login_attempts(
          id INTEGER PRIMARY KEY,
          ip TEXT NOT NULL,
          at REAL NOT NULL,
          username TEXT
        );
        """)

        # Migración sencilla y segura para bases de datos ya existentes.
        columnas_users = {r["name"] for r in d.execute("PRAGMA table_info(users)")}
        if "totp_last" not in columnas_users:
            d.execute("ALTER TABLE users ADD COLUMN totp_last INTEGER DEFAULT -1")
        if "role" not in columnas_users:
            d.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")

        columnas_tasks = {r["name"] for r in d.execute("PRAGMA table_info(tasks)")}
        if "status" not in columnas_tasks:
            d.execute("ALTER TABLE tasks ADD COLUMN status TEXT NOT NULL DEFAULT 'pendiente'")
        if "priority" not in columnas_tasks:
            d.execute("ALTER TABLE tasks ADD COLUMN priority TEXT NOT NULL DEFAULT 'media'")
        if "due_date" not in columnas_tasks:
            d.execute("ALTER TABLE tasks ADD COLUMN due_date TEXT")
        if "created_at" not in columnas_tasks:
            d.execute("ALTER TABLE tasks ADD COLUMN created_at TEXT")
        if "updated_at" not in columnas_tasks:
            d.execute("ALTER TABLE tasks ADD COLUMN updated_at TEXT")

        d.executescript("""
        CREATE INDEX IF NOT EXISTS idx_tasks_user ON tasks(user_id);
        CREATE INDEX IF NOT EXISTS idx_audit_user ON audit(user_id);
        CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
        CREATE INDEX IF NOT EXISTS idx_codes_user ON recovery_codes(user_id);
        CREATE INDEX IF NOT EXISTS idx_attempts_ip ON login_attempts(ip, at);
        """)

        # La base contiene hashes y datos cifrados, pero igual debe ser privada.
        try:
            Path(app.config["DB"]).chmod(0o600)
        except OSError:
            pass


def audit(evento, uid=None):
    """Registra un evento sin guardar contraseñas, códigos ni secretos (RNF06)."""
    if uid is None:
        uid = session.get("uid")
    ip = request.remote_addr or "?"
    db().execute("INSERT INTO audit(user_id,ip,event) VALUES(?,?,?)",
                 (uid, ip, evento))
    logging.info("user=%s ip=%s event=%s", uid, ip, evento)


# ---------------------------------------------------------------------------
# Utilidades criptográficas y de sesión
# ---------------------------------------------------------------------------
def enc(texto):
    return cipher.encrypt(texto.encode()).decode()


def dec(texto):
    """Descifra; si el dato fue alterado, falla cerrado y deja auditoría."""
    try:
        return cipher.decrypt(texto.encode()).decode()
    except (InvalidToken, ValueError):
        audit("dato_ilegible")
        abort(500)


def stamp(h):
    """Huella del hash de contraseña; invalida enlaces al cambiarla."""
    return hashlib.sha256(h.encode()).hexdigest()[:16]


def hash_sid(sid):
    return hashlib.sha256(sid.encode()).hexdigest()


def hash_codigo(codigo):
    """Los códigos de recuperación se guardan como hash, nunca en claro."""
    limpio = codigo.replace("-", "").replace(" ", "").upper()
    return hashlib.sha256(limpio.encode()).hexdigest()


def start_session(uid):
    """Crea una sesión en el servidor y rota el identificador (anti-fijación)."""
    session.clear()
    sid = secrets.token_urlsafe(32)
    session.permanent = True
    session["uid"] = uid
    session["sid"] = sid
    session["csrf"] = secrets.token_urlsafe(32)
    ahora = time.time()
    db().execute(
        "INSERT INTO sessions(id,user_id,created,last_seen,ip,user_agent) "
        "VALUES(?,?,?,?,?,?)",
        (hash_sid(sid), uid, ahora, ahora, request.remote_addr or "?",
         (request.user_agent.string or "")[:200]))
    db().execute("UPDATE users SET fails=0, locked=0 WHERE id=?", (uid,))
    db().execute("DELETE FROM login_attempts WHERE ip=?", (request.remote_addr or "?",))
    audit("login_ok", uid)


def sesion_valida():
    """Comprueba la sesión en servidor y aplica 15 minutos de inactividad."""
    sid = session.get("sid")
    uid = session.get("uid")
    if not sid or not uid:
        return False
    fila = db().execute("SELECT * FROM sessions WHERE id=? AND user_id=?",
                        (hash_sid(sid), uid)).fetchone()
    if not fila or fila["revoked"]:
        return False
    ahora = time.time()
    if ahora - fila["last_seen"] > SESION_SEGUNDOS:
        db().execute("UPDATE sessions SET revoked=1 WHERE id=?", (fila["id"],))
        return False
    db().execute("UPDATE sessions SET last_seen=? WHERE id=?", (ahora, fila["id"]))
    return True


def revocar_sesiones(uid, excepto=None):
    if excepto:
        db().execute("UPDATE sessions SET revoked=1 WHERE user_id=? AND id<>?",
                     (uid, excepto))
    else:
        db().execute("UPDATE sessions SET revoked=1 WHERE user_id=?", (uid,))


def proteger_sesion():
    """Antes de cada vista: invalida cookies de sesiones revocadas o vencidas."""
    if request.endpoint == "static":
        return None
    if "uid" in session and not sesion_valida():
        session.clear()
        flash("Tu sesión expiró o fue revocada. Ingresa de nuevo.", "error")
        if request.endpoint not in {"login", "register", "recover", "reset"}:
            return redirect(url_for("login"))
    return None


app.before_request(proteger_sesion)


def admin_required(view):
    """Exige rol administrador consultado en la base (no en la cookie)."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        fila = db().execute("SELECT role FROM users WHERE id=?",
                            (session.get("uid"),)).fetchone()
        if not fila or fila["role"] != "admin":
            audit("acceso_admin_denegado")
            abort(403)
        return view(*args, **kwargs)
    return wrapped


# ---------------------------------------------------------------------------
# Utilidades de autenticación
# ---------------------------------------------------------------------------
def fail(user):
    """Suma un fallo; al quinto bloquea 15 minutos (RNF04)."""
    n = (user["fails"] or 0) + 1
    if n >= 5:
        db().execute("UPDATE users SET fails=0, locked=? WHERE id=?",
                     (time.time() + 900, user["id"]))
        audit("cuenta_bloqueada", user["id"])
    else:
        db().execute("UPDATE users SET fails=? WHERE id=?", (n, user["id"]))
        audit("autenticacion_fallida", user["id"])


def buscar_paso_totp(secreto, codigo, ultimo=-1):
    """Devuelve el paso TOTP válido o None. Rechaza códigos ya usados.

    valid_window=1 admite desfase de reloj de ±30 s. Se guarda el paso usado
    en users.totp_last para que el mismo código no sirva dos veces (replay).
    """
    if not re.fullmatch(r"\d{6}", codigo or ""):
        return None
    totp = pyotp.TOTP(secreto)
    actual = int(time.time()) // 30
    # Se prueba primero el paso actual y luego los extremos del margen.
    for paso in (actual, actual + 1, actual - 1):
        if hmac.compare_digest(totp.at(paso * 30), codigo):
            if paso <= ultimo:
                return None
            return paso
    return None


def verificar_totp(user, codigo):
    try:
        secreto = dec(user["totp"])
    except InvalidToken:
        abort(500)
    ultimo = user["totp_last"] if user["totp_last"] is not None else -1
    return buscar_paso_totp(secreto, codigo, ultimo)


def usar_codigo_recuperacion(uid, codigo):
    """Consume un código de recuperación de un solo uso."""
    if not codigo:
        return False
    cur = db().execute(
        "UPDATE recovery_codes SET used=1 "
        "WHERE user_id=? AND code_hash=? AND used=0",
        (uid, hash_codigo(codigo)))
    return cur.rowcount == 1


def generar_codigos_recuperacion(uid):
    """Crea 10 códigos nuevos, invalida los anteriores y devuelve los claros una vez."""
    db().execute("DELETE FROM recovery_codes WHERE user_id=?", (uid,))
    codigos = []
    for _ in range(10):
        crudo = secrets.token_hex(5).upper()       # 40 bits aleatorios
        codigo = f"{crudo[:5]}-{crudo[5:]}"
        db().execute("INSERT INTO recovery_codes(user_id,code_hash) VALUES(?,?)",
                     (uid, hash_codigo(codigo)))
        codigos.append(codigo)
    return codigos


def captcha_requerido(ip):
    """¿Hay 3 o más fallos de login recientes desde esta IP?"""
    if not ip:
        return False
    n = db().execute(
        "SELECT COUNT(*) FROM login_attempts WHERE ip=? AND at>?",
        (ip, time.time() - 900)).fetchone()[0]
    return n >= CAPTCHA_FALLOS


def nuevo_captcha():
    """Reto aritmético accesible; la respuesta queda solo en memoria del servidor."""
    a, b = secrets.randbelow(9) + 1, secrets.randbelow(9) + 1
    nonce = secrets.token_urlsafe(16)
    ahora = time.time()
    # Limpieza perezosa de retos vencidos.
    for clave, valor in list(captchas.items()):
        if valor[1] < ahora:
            captchas.pop(clave, None)
    captchas[nonce] = (str(a + b), ahora + CAPTCHA_SEGUNDOS,
                       request.remote_addr or "?")
    session["captcha_nonce"] = nonce
    return f"¿Cuánto es {a} + {b}?"


def validar_captcha():
    nonce = session.pop("captcha_nonce", None)
    respuesta = request.form.get("captcha", "").strip()
    dato = captchas.pop(nonce, None) if nonce else None
    if not dato:
        return False
    valor, expira, ip = dato
    if expira < time.time() or ip != (request.remote_addr or "?"):
        return False
    return hmac.compare_digest(respuesta, valor)


def registrar_fallo_login(ip, usuario):
    if not ip:
        return
    db().execute("INSERT INTO login_attempts(ip,at,username) VALUES(?,?,?)",
                 (ip, time.time(), (usuario or "")[:30]))
    # Limpieza ocasional para que la tabla no crezca sin límite.
    if secrets.randbelow(100) == 0:
        db().execute("DELETE FROM login_attempts WHERE at<?", (time.time() - 86400,))


def pagina_login(captcha_pregunta=None):
    if captcha_pregunta is None and captcha_requerido(request.remote_addr or "?"):
        captcha_pregunta = nuevo_captcha()
    return render_template("auth.html", title="Ingresar", register=False,
                           captcha_pregunta=captcha_pregunta)


# ---------------------------------------------------------------------------
# Registro, login, 2FA y recuperación
# ---------------------------------------------------------------------------
@app.route("/registro", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", u) or not 12 <= len(p) <= 128:
            flash("Usuario: 3 a 30 letras, números o _. Contraseña: 12 a 128 caracteres.",
                  "error")
        else:
            try:
                cur = db().execute("INSERT INTO users(username,password) VALUES(?,?)",
                                   (u, generate_password_hash(p)))
                audit("registro", cur.lastrowid)
                flash("Cuenta creada. Ya puedes ingresar.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                # Mensaje genérico: no confirma si el usuario existía (enumeración).
                audit("registro_rechazado")
                flash("No fue posible registrar esos datos.", "error")
    return render_template("auth.html", title="Crear cuenta", register=True,
                           captcha_pregunta=None)


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("username", "").strip()
        clave = request.form.get("password", "")[:128]
        ip = request.remote_addr or "?"
        # Se consulta primero para poder contar el fallo aunque falte el CAPTCHA.
        u = db().execute("SELECT * FROM users WHERE username=?", (usuario,)).fetchone()
        ahora = time.time()
        bloqueado = bool(u and (u["locked"] or 0) > ahora)

        if captcha_requerido(ip):
            if not validar_captcha():
                if u and not bloqueado:
                    fail(u)                       # mantiene el bloqueo de RNF04
                registrar_fallo_login(ip, usuario)
                audit("captcha_fallido", u["id"] if u else None)
                flash("Completa la verificación humana para continuar.", "error")
                return pagina_login()

        try:
            ok = check_password_hash(u["password"] if u else DUMMY, clave)
        except (ValueError, TypeError):
            ok = False

        if u and ok and not bloqueado:
            if u["totp"]:
                # Paso previo al segundo factor: no se abre sesión todavía.
                session.clear()
                session.permanent = True
                session["pre"] = u["id"]
                session["pre_at"] = ahora
                session["csrf"] = secrets.token_urlsafe(32)
                return redirect(url_for("second_factor"))
            start_session(u["id"])
            return redirect(url_for("tasks"))

        if u and not bloqueado:
            fail(u)
        else:
            # Usuario inexistente o bloqueado: mismo evento genérico.
            audit("login_rechazado", u["id"] if u else None)
        registrar_fallo_login(ip, usuario)
        flash("Credenciales inválidas o cuenta bloqueada temporalmente.", "error")
        return pagina_login()
    return pagina_login()


@app.route("/2fa", methods=["GET", "POST"])
def second_factor():
    u = db().execute("SELECT * FROM users WHERE id=?",
                     (session.get("pre"),)).fetchone()
    ahora = time.time()
    if (not u or (u["locked"] or 0) >= ahora
            or ahora - session.get("pre_at", 0) > PRE_2FA_SEGUNDOS):
        session.clear()
        flash("El paso de verificación expiró. Ingresa de nuevo.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        codigo = request.form.get("code", "").strip()[:20]
        paso = verificar_totp(u, codigo)
        if paso is not None:
            db().execute("UPDATE users SET totp_last=? WHERE id=?", (paso, u["id"]))
            start_session(u["id"])
            audit("login_2fa_ok", u["id"])
            return redirect(url_for("tasks"))
        if usar_codigo_recuperacion(u["id"], codigo):
            start_session(u["id"])
            audit("login_2fa_recuperacion", u["id"])
            return redirect(url_for("tasks"))
        fail(u)
        audit("2fa_fallido", u["id"])
        actualizado = db().execute("SELECT locked FROM users WHERE id=?", (u["id"],)).fetchone()
        if (actualizado["locked"] or 0) >= time.time():
            session.clear()
            flash("Demasiados códigos incorrectos. Cuenta bloqueada 15 minutos.", "error")
            return redirect(url_for("login"))
        flash("Código incorrecto.", "error")

    return render_template("otp.html", modo="login", title="Segundo factor",
                           secret=None, qr=None)


@app.route("/2fa/activar", methods=["GET", "POST"])
@login_required
def enable_2fa():
    u = db().execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
    if u["totp"]:
        flash("El segundo factor ya está activo.", "info")
        return redirect(url_for("cuenta"))

    # El secreto pendiente viaja cifrado en la cookie firmada, nunca en claro.
    pendiente = session.get("nuevo_totp")
    if pendiente:
        try:
            secreto = cipher.decrypt(pendiente.encode()).decode()
        except InvalidToken:
            abort(500)
    else:
        secreto = pyotp.random_base32()
        session["nuevo_totp"] = enc(secreto)

    if request.method == "POST":
        paso = buscar_paso_totp(secreto, request.form.get("code", "").strip())
        if paso is not None:
            db().execute("UPDATE users SET totp=?, totp_last=? WHERE id=?",
                         (enc(secreto), paso, u["id"]))
            session.pop("nuevo_totp", None)
            codigos = generar_codigos_recuperacion(u["id"])
            audit("2fa_activado", u["id"])
            return render_template("recovery_codes.html", codigos=codigos,
                                   title="Guarda tus códigos de recuperación")
        flash("Código incorrecto. Verifica la hora de tu teléfono.", "error")

    uri = pyotp.TOTP(secreto).provisioning_uri(name=u["username"],
                                               issuer_name="SecureTask")
    qr = segno.make(uri).svg_data_uri(scale=5, light="#fff", dark="#000")
    return render_template("otp.html", modo="activar", title="Activar segundo factor",
                           secret=secreto, qr=qr)


@app.get("/cuenta")
@login_required
def cuenta():
    u = db().execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
    sesiones = db().execute(
        "SELECT * FROM sessions WHERE user_id=? AND revoked=0 ORDER BY last_seen DESC",
        (u["id"],)).fetchall()
    actual = hash_sid(session.get("sid", ""))
    lista = []
    for s in sesiones:
        if time.time() - s["last_seen"] > SESION_SEGUNDOS:
            continue
        lista.append({
            "id": s["id"],
            "actual": hmac.compare_digest(s["id"], actual),
            "creada": datetime.fromtimestamp(s["created"], timezone.utc)
                              .strftime("%d/%m/%Y %H:%M UTC"),
            "vista": datetime.fromtimestamp(s["last_seen"], timezone.utc)
                             .strftime("%d/%m/%Y %H:%M UTC"),
            "ip": s["ip"],
            "agente": s["user_agent"] or "—",
        })
    codigos = db().execute(
        "SELECT COUNT(*) FROM recovery_codes WHERE user_id=? AND used=0",
        (u["id"],)).fetchone()[0]
    return render_template("cuenta.html", title="Mi cuenta", usuario=u,
                           sesiones=lista, codigos_restantes=codigos)


@app.post("/cuenta/clave")
@login_required
def cambiar_clave():
    actual = request.form.get("actual", "")
    nueva = request.form.get("nueva", "")
    confirmar = request.form.get("confirmar", "")
    u = db().execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
    if not 12 <= len(nueva) <= 128:
        flash("La nueva contraseña debe tener entre 12 y 128 caracteres.", "error")
        return redirect(url_for("cuenta"))
    if nueva != confirmar:
        flash("La confirmación no coincide.", "error")
        return redirect(url_for("cuenta"))
    try:
        correcta = check_password_hash(u["password"], actual[:128])
    except (ValueError, TypeError):
        correcta = False
    if not correcta:
        flash("La contraseña actual no es correcta.", "error")
        return redirect(url_for("cuenta"))
    if check_password_hash(u["password"], nueva):
        flash("La nueva contraseña debe ser diferente de la actual.", "error")
        return redirect(url_for("cuenta"))
    db().execute("UPDATE users SET password=? WHERE id=?",
                 (generate_password_hash(nueva), u["id"]))
    # Invalida las demás sesiones, pero conserva la actual.
    revocar_sesiones(u["id"], excepto=hash_sid(session["sid"]))
    audit("clave_cambiada", u["id"])
    flash("Contraseña actualizada. Las demás sesiones fueron cerradas.", "success")
    return redirect(url_for("cuenta"))


@app.post("/cuenta/sesiones/<sid>/revocar")
@login_required
def revocar_sesion(sid):
    fila = db().execute("SELECT * FROM sessions WHERE id=? AND user_id=?",
                        (sid, session["uid"])).fetchone()
    if not fila:
        abort(404)
    db().execute("UPDATE sessions SET revoked=1 WHERE id=?", (sid,))
    audit("sesion_revocada", session["uid"])
    if hmac.compare_digest(sid, hash_sid(session.get("sid", ""))):
        session.clear()
        flash("Cerraste esta sesión.", "success")
        return redirect(url_for("login"))
    flash("Sesión revocada.", "success")
    return redirect(url_for("cuenta"))


@app.post("/cuenta/2fa/codigos")
@login_required
def regenerar_codigos():
    u = db().execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
    if not u["totp"]:
        flash("Primero activa el segundo factor.", "error")
        return redirect(url_for("cuenta"))
    try:
        correcta = check_password_hash(u["password"],
                                       request.form.get("actual", "")[:128])
    except (ValueError, TypeError):
        correcta = False
    if not correcta:
        flash("La contraseña actual no es correcta.", "error")
        return redirect(url_for("cuenta"))
    codigos = generar_codigos_recuperacion(u["id"])
    audit("codigos_regenerados", u["id"])
    return render_template("recovery_codes.html", codigos=codigos,
                           title="Nuevos códigos de recuperación")


@app.post("/salir")
@login_required
def logout():
    sid = session.get("sid")
    audit("logout")
    if sid:
        db().execute("UPDATE sessions SET revoked=1 WHERE id=? AND user_id=?",
                     (hash_sid(sid), session["uid"]))
    session.clear()
    flash("Sesión cerrada.", "success")
    return redirect(url_for("login"))


@app.route("/recuperar", methods=["GET", "POST"])
def recover():
    if request.method == "POST":
        usuario = request.form.get("username", "").strip()
        u = db().execute("SELECT * FROM users WHERE username=?", (usuario,)).fetchone()
        if u:
            token = signer.dumps([u["id"], stamp(u["password"])])
            # Correo simulado del laboratorio. URL fija para no confiar en Host.
            print("Recuperación:", "https://127.0.0.1:5000/restablecer/" + token,
                  flush=True)
            audit("recuperacion_solicitada", u["id"])
        else:
            # Trabajo criptográfico similar para no filtrar existencia por tiempo.
            signer.dumps([0, stamp(DUMMY)])
        flash("Si la cuenta existe, se generó un enlace válido por 10 minutos.", "info")
    return render_template("account.html", title="Recuperar contraseña", reset=False)


@app.route("/restablecer/<token>", methods=["GET", "POST"])
def reset(token):
    try:
        uid, marca = signer.loads(token, max_age=600)
    except BadSignature:
        abort(400)
    u = db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u or not hmac.compare_digest(marca, stamp(u["password"])):
        abort(400)
    if request.method == "POST":
        pw = request.form.get("password", "")
        if 12 <= len(pw) <= 128:
            db().execute("UPDATE users SET password=?, fails=0, locked=0 WHERE id=?",
                         (generate_password_hash(pw), uid))
            # Un cambio de contraseña invalida todas las sesiones y el enlace.
            revocar_sesiones(uid)
            audit("clave_restablecida", uid)
            session.clear()
            flash("Contraseña actualizada. Ingresa con la nueva clave.", "success")
            return redirect(url_for("login"))
        flash("Usa entre 12 y 128 caracteres.", "error")
    return render_template("account.html", title="Nueva contraseña", reset=True)


# ---------------------------------------------------------------------------
# Tareas
# ---------------------------------------------------------------------------
def leer_tarea():
    """Valida en servidor y cifra título y descripción (RNF01 y RNF02)."""
    titulo = request.form.get("title", "").strip()
    cuerpo = request.form.get("body", "").strip()
    estado = request.form.get("status", "pendiente")
    prioridad = request.form.get("priority", "media")
    vence = request.form.get("due_date", "").strip()
    if not 1 <= len(titulo) <= 100 or len(cuerpo) > 1000:
        abort(400)
    if estado not in ESTADOS or prioridad not in PRIORIDADES:
        abort(400)
    if vence:
        try:
            date.fromisoformat(vence)
        except ValueError:
            abort(400)
        if len(vence) != 10:
            abort(400)
    return {
        "title": enc(titulo), "body": enc(cuerpo), "status": estado,
        "priority": prioridad, "due_date": vence or None,
    }


def own_task(tid):
    """Devuelve una tarea solo si pertenece al usuario; si no, 404 (RNF03)."""
    fila = db().execute("SELECT * FROM tasks WHERE id=? AND user_id=?",
                        (tid, session["uid"])).fetchone()
    if not fila:
        audit("acceso_denegado")
        abort(404)
    return {
        "id": fila["id"], "title": dec(fila["title"]), "body": dec(fila["body"]),
        "status": fila["status"], "priority": fila["priority"],
        "due_date": fila["due_date"] or "", "created_at": fila["created_at"],
    }


def texto_fecha(iso):
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return ""


@app.route("/tareas", methods=["GET", "POST"])
@login_required
def tasks():
    if request.method == "POST":
        t = leer_tarea()
        db().execute(
            "INSERT INTO tasks(user_id,title,body,status,priority,due_date) "
            "VALUES(?,?,?,?,?,?)",
            (session["uid"], t["title"], t["body"], t["status"], t["priority"],
             t["due_date"]))
        audit("tarea_creada")
        flash("Tarea creada.", "success")
        return redirect(url_for("tasks"))

    # Filtros: la búsqueda se hace en memoria porque título y cuerpo están cifrados.
    q = request.args.get("q", "").strip()[:100]
    estado = request.args.get("estado", "")
    prioridad = request.args.get("prioridad", "")
    orden = request.args.get("orden", "recientes")
    if estado not in ESTADOS:
        estado = ""
    if prioridad not in PRIORIDADES:
        prioridad = ""
    if orden not in {"recientes", "limite", "prioridad"}:
        orden = "recientes"

    filas = db().execute("SELECT * FROM tasks WHERE user_id=? ORDER BY id DESC",
                         (session["uid"],)).fetchall()
    hoy = date.today()
    todas = []
    for r in filas:
        item = {
            "id": r["id"], "title": dec(r["title"]), "body": dec(r["body"]),
            "status": r["status"], "priority": r["priority"],
            "due_date": r["due_date"] or "", "due_texto": texto_fecha(r["due_date"]),
            "vencida": bool(r["due_date"] and r["status"] != "completada"
                            and date.fromisoformat(r["due_date"]) < hoy),
        }
        todas.append(item)

    stats = {"total": len(todas)}
    for clave in ESTADOS:
        stats[clave] = sum(1 for t in todas if t["status"] == clave)

    visibles = []
    for t in todas:
        if estado and t["status"] != estado:
            continue
        if prioridad and t["priority"] != prioridad:
            continue
        if q and q.casefold() not in (t["title"] + " " + t["body"]).casefold():
            continue
        visibles.append(t)
    if orden == "limite":
        visibles.sort(key=lambda t: (not bool(t["due_date"]), t["due_date"] or "9999-12-31", -t["id"]))
    elif orden == "prioridad":
        rango = {"alta": 0, "media": 1, "baja": 2}
        visibles.sort(key=lambda t: (rango[t["priority"]],
                                     not bool(t["due_date"]), t["due_date"] or "9999-12-31"))

    nueva = {"title": "", "body": "", "status": "pendiente",
             "priority": "media", "due_date": ""}
    return render_template("tasks.html", tareas=visibles, stats=stats, q=q,
                           estado=estado, prioridad=prioridad, orden=orden,
                           estados=ESTADOS, prioridades=PRIORIDADES,
                           mostrando=len(visibles), total=len(todas),
                           tarea=nueva)


@app.route("/tareas/<int:tid>/editar", methods=["GET", "POST"])
@login_required
def edit(tid):
    tarea = own_task(tid)
    if request.method == "POST":
        t = leer_tarea()
        db().execute(
            "UPDATE tasks SET title=?, body=?, status=?, priority=?, due_date=?, "
            "updated_at=CURRENT_TIMESTAMP WHERE id=? AND user_id=?",
            (t["title"], t["body"], t["status"], t["priority"], t["due_date"],
             tid, session["uid"]))
        audit("tarea_editada")
        flash("Tarea actualizada.", "success")
        return redirect(url_for("tasks"))
    return render_template("task_edit.html", tarea=tarea, estados=ESTADOS,
                           prioridades=PRIORIDADES)


@app.post("/tareas/<int:tid>/eliminar")
@login_required
def delete(tid):
    own_task(tid)
    db().execute("DELETE FROM tasks WHERE id=? AND user_id=?",
                 (tid, session["uid"]))
    audit("tarea_eliminada")
    flash("Tarea eliminada.", "success")
    return redirect(url_for("tasks"))


# ---------------------------------------------------------------------------
# Actividad propia y panel de administración
# ---------------------------------------------------------------------------
@app.get("/actividad")
@login_required
def activity():
    rows = db().execute(
        "SELECT at,ip,event FROM audit WHERE user_id=? ORDER BY id DESC LIMIT 30",
        (session["uid"],)).fetchall()
    return render_template("activity.html", rows=rows)


def fecha_iso(valor):
    if not valor:
        return ""
    try:
        return date.fromisoformat(valor).isoformat()
    except ValueError:
        return ""


@app.get("/admin/auditoria")
@login_required
@admin_required
def admin_audit():
    usuario = request.args.get("usuario", "").strip()[:30]
    evento = request.args.get("evento", "").strip()[:60]
    ip = request.args.get("ip", "").strip()[:45]
    desde = fecha_iso(request.args.get("desde", "").strip())
    hasta = fecha_iso(request.args.get("hasta", "").strip())

    condiciones, params = [], []
    if usuario:
        condiciones.append("u.username=?")
        params.append(usuario)
    if evento:
        condiciones.append("a.event=?")
        params.append(evento)
    if ip:
        condiciones.append("a.ip=?")
        params.append(ip)
    if desde:
        condiciones.append("date(a.at)>=date(?)")
        params.append(desde)
    if hasta:
        condiciones.append("date(a.at)<=date(?)")
        params.append(hasta)

    sql = ("SELECT a.at,a.ip,a.event,u.username FROM audit a "
           "LEFT JOIN users u ON u.id=a.user_id")
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    sql += " ORDER BY a.id DESC LIMIT 200"
    rows = db().execute(sql, params).fetchall()
    eventos = [r[0] for r in db().execute(
        "SELECT DISTINCT event FROM audit ORDER BY event").fetchall()]
    audit("admin_consulta")
    return render_template("admin.html", rows=rows, eventos=eventos,
                           filtros={"usuario": usuario, "evento": evento,
                                    "ip": ip, "desde": desde, "hasta": hasta})


# ---------------------------------------------------------------------------
# Contexto, errores y arranque
# ---------------------------------------------------------------------------
@app.context_processor
def contexto():
    usuario = None
    if session.get("uid"):
        usuario = db().execute("SELECT username,role FROM users WHERE id=?",
                               (session["uid"],)).fetchone()
    return {"usuario_actual": usuario,
            "es_admin": bool(usuario and usuario["role"] == "admin")}


def error_page(e):
    mensajes = {
        400: "La solicitud no es válida, faltó el token CSRF o el enlace expiró.",
        403: "No tienes permisos para esta acción.",
        404: "No encontramos ese recurso.",
        413: "El envío es demasiado grande.",
        429: "Demasiados intentos. Espera un minuto.",
        500: "Ocurrió un error interno. No se muestran detalles técnicos.",
    }
    return render_template("error.html", code=e.code,
                           mensaje=mensajes.get(e.code, "Ocurrió un error.")), e.code


for codigo in (400, 403, 404, 413, 429, 500):
    app.register_error_handler(codigo, error_page)


@app.before_request
def rate_limit():
    """Máximo 20 POST sensibles por minuto e IP (RNF04)."""
    if request.method != "POST":
        return None
    if request.endpoint not in {"login", "register", "second_factor", "recover",
                                "reset", "cambiar_clave", "regenerar_codigos"}:
        return None
    ahora, ip = time.time(), request.remote_addr or "?"
    hits[ip] = [t for t in hits.get(ip, []) if ahora - t < 60] + [ahora]
    if len(hits[ip]) > 20:
        abort(429)
    return None


@app.cli.command("crear-admin")
@click.option("--usuario", prompt="Usuario administrador")
@click.option("--clave", prompt=True, hide_input=True, confirmation_prompt=True)
def crear_admin(usuario, clave):
    """Crea o actualiza un administrador sin dejar credenciales en el código."""
    if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", usuario):
        raise click.ClickException("Usuario inválido.")
    if not 12 <= len(clave) <= 128:
        raise click.ClickException("La clave debe tener entre 12 y 128 caracteres.")
    with app.app_context():
        u = db().execute("SELECT id FROM users WHERE username=?", (usuario,)).fetchone()
        if u:
            db().execute("UPDATE users SET password=?, role='admin' WHERE id=?",
                         (generate_password_hash(clave), u["id"]))
            click.echo("Administrador actualizado.")
        else:
            db().execute("INSERT INTO users(username,password,role) VALUES(?,?,'admin')",
                         (usuario, generate_password_hash(clave)))
            click.echo("Administrador creado.")
        click.echo("Ingresa con esas credenciales en la URL del servidor.")


class Manejador(WSGIRequestHandler):
    """Hallazgo del laboratorio (nmap -sV y ZAP): el servidor anunciaba
    'Werkzeug/3.1.9 Python/3.12'. Ahora la cabecera Server no da versiones."""

    def version_string(self):
        return "SecureTask"


init_db()
if __name__ == "__main__":
    # Por defecto solo escucha en loopback; Docker define SECURETASK_HOST=0.0.0.0.
    app.run(host=os.environ.get("SECURETASK_HOST", "127.0.0.1"), port=5000,
            ssl_context="adhoc", debug=False, request_handler=Manejador)
