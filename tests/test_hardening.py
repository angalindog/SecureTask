"""Pruebas de endurecimiento agregadas en las fases 2 a 4.

Las 12 pruebas originales de test_security.py se conservan intactas en su
intención; este archivo agrega cobertura para los hallazgos de la auditoría.
"""
import re
import sqlite3
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import pyotp
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import app as m
from security import load_key

B = "https://localhost"
PW = "ClaveSegura123!"
PW2 = "OtraClaveSegura456!"


@pytest.fixture(autouse=True)
def fresh(tmp_path):
    m.app.config.update(TESTING=True, DB=str(tmp_path / "t.db"))
    m.init_db()
    m.hits.clear()
    m.captchas.clear()


def get(c, path, follow=False):
    return c.get(path, base_url=B, follow_redirects=follow)


def token(c, path="/registro"):
    html = get(c, path).get_data(as_text=True)
    encontrado = re.search(r'name="csrf" value="([^"]+)"', html)
    assert encontrado, "No se encontró el token CSRF"
    return encontrado.group(1)


def post(c, path, token_path=None, **data):
    data["csrf"] = token(c, token_path or "/registro")
    return c.post(path, data=data, base_url=B)


def register(c, name, password=PW):
    return post(c, "/registro", username=name, password=password)


def client():
    return m.app.test_client()


def login(c, name, password=PW):
    r = get(c, "/")
    csrf = re.search(r'name="csrf" value="([^"]+)"', r.get_data(as_text=True)).group(1)
    return c.post("/", data={"csrf": csrf, "username": name, "password": password},
                  base_url=B)


def user(name, password=PW):
    c = client()
    register(c, name, password)
    r = login(c, name, password)
    assert r.status_code == 302 and r.headers["Location"].endswith("/tareas")
    return c


def logout(c):
    return post(c, "/salir", token_path="/tareas")


def activate_2fa(c):
    html = get(c, "/2fa/activar").get_data(as_text=True)
    secreto = re.search(r"<code>([A-Z2-7]{16,})</code>", html).group(1)
    codigo = pyotp.TOTP(secreto).now()
    r = post(c, "/2fa/activar", token_path="/2fa/activar", code=codigo)
    cuerpo = r.get_data(as_text=True)
    codigos = re.findall(r"<code>([A-F0-9]{5}-[A-F0-9]{5})</code>", cuerpo)
    assert r.status_code == 200 and len(codigos) == 10
    return secreto, codigo, codigos


def login_2fa(c, codigo):
    html = get(c, "/2fa").get_data(as_text=True)
    csrf = re.search(r'name="csrf" value="([^"]+)"', html).group(1)
    return c.post("/2fa", data={"csrf": csrf, "code": codigo}, base_url=B)


def query(sql, args=()):
    with m.app.app_context():
        return m.db().execute(sql, args).fetchall()


def sid_hash(c):
    with c.session_transaction(base_url=B) as s:
        return m.hash_sid(s["sid"])


def test_totp_no_se_puede_reutilizar():
    c = user("ana")
    secreto, codigo_usado, _ = activate_2fa(c)
    logout(c)

    assert login(c, "ana").status_code == 302
    r = login_2fa(c, codigo_usado)
    assert r.status_code == 200
    assert "Código incorrecto" in r.get_data(as_text=True)

    # El paso siguiente sí se acepta (ventana de ±30 s).
    futuro = pyotp.TOTP(secreto).at(time.time() + 30)
    r = login_2fa(c, futuro)
    assert r.status_code == 302 and r.headers["Location"].endswith("/tareas")
    assert "login_2fa_ok" in {fila[0] for fila in query("SELECT event FROM audit")}


def test_codigos_recuperacion_un_solo_uso_y_hash():
    c = user("ana")
    _, _, codigos = activate_2fa(c)
    logout(c)
    assert login(c, "ana").status_code == 302

    r = login_2fa(c, codigos[0])
    assert r.status_code == 302 and r.headers["Location"].endswith("/tareas")
    assert "login_2fa_recuperacion" in {f[0] for f in query("SELECT event FROM audit")}

    fila = query("SELECT code_hash, used FROM recovery_codes LIMIT 1")[0]
    assert len(fila["code_hash"]) == 64
    assert codigos[0] not in fila["code_hash"]
    assert fila["used"] == 1

    logout(c)
    assert login(c, "ana").status_code == 302
    r = login_2fa(c, codigos[0])          # reutilización: debe fallar
    assert r.status_code == 200 and "Código incorrecto" in r.get_data(as_text=True)
    r = login_2fa(c, codigos[1])          # otro código: entra
    assert r.status_code == 302 and r.headers["Location"].endswith("/tareas")


def test_captcha_tras_tres_fallos_y_respuesta_solo_servidor():
    c = user("ana")
    logout(c)
    for _ in range(3):
        assert login(c, "ana", "clave-mala").status_code == 200

    html = get(c, "/").get_data(as_text=True)
    pregunta = re.search(r"¿Cuánto es (\d+) \+ (\d+)\?", html)
    assert pregunta
    with c.session_transaction(base_url=B) as s:
        assert "captcha_nonce" in s
        assert "captcha_answer" not in s

    # Sin resolver el CAPTCHA no se valida la contraseña, aunque sea correcta.
    r = login(c, "ana")
    assert r.status_code == 200 and "Completa la verificación" in r.get_data(as_text=True)

    html = get(c, "/").get_data(as_text=True)
    csrf = re.search(r'name="csrf" value="([^"]+)"', html).group(1)
    a, b = re.search(r"¿Cuánto es (\d+) \+ (\d+)\?", html).groups()
    r = c.post("/", base_url=B, data={
        "csrf": csrf, "username": "ana", "password": PW,
        "captcha": str(int(a) + int(b))})
    assert r.status_code == 302 and r.headers["Location"].endswith("/tareas")
    assert query("SELECT fails FROM users WHERE username='ana'")[0][0] == 0


def test_cambio_clave_revoca_otras_sesiones():
    a = user("ana")
    b = user("ana")
    r = post(b, "/cuenta/clave", actual=PW, nueva=PW2, confirmar=PW2)
    assert r.status_code == 302

    assert get(a, "/tareas", follow=False).status_code == 302
    assert get(b, "/tareas", follow=False).status_code == 200
    logout(b)
    assert login(b, "ana", PW).status_code == 200
    assert login(b, "ana", PW2).status_code == 302


def test_revocar_sesion_en_servidor_y_ajena_404():
    a = user("ana")
    b = user("ana")
    hash_a, hash_b = sid_hash(a), sid_hash(b)
    assert hash_a != hash_b

    html = get(b, "/cuenta").get_data(as_text=True)
    assert html.count("/revocar") >= 2
    r = post(b, f"/cuenta/sesiones/{hash_a}/revocar", token_path="/cuenta")
    assert r.status_code == 302
    assert get(a, "/tareas", follow=False).status_code == 302
    assert get(b, "/tareas", follow=False).status_code == 200

    beto = user("beto")
    r = post(beto, f"/cuenta/sesiones/{hash_b}/revocar", token_path="/cuenta")
    assert r.status_code == 404


def test_sesion_expira_por_inactividad():
    c = user("ana")
    h = sid_hash(c)
    with m.app.app_context():
        m.db().execute("UPDATE sessions SET last_seen=? WHERE id=?",
                       (time.time() - 901, h))
    assert get(c, "/tareas", follow=False).status_code == 302
    assert get(c, "/tareas", follow=False).headers["Location"].endswith("/")


def test_rotacion_de_sesion_al_entrar():
    c = client()
    get(c, "/registro")
    with c.session_transaction(base_url=B) as s:
        antes = s.get("sid")
    register(c, "ana")
    r = login(c, "ana")
    assert r.status_code == 302
    with c.session_transaction(base_url=B) as s:
        despues = s.get("sid")
    assert despues and despues != antes


def test_reset_revoca_sesiones_y_token_un_solo_uso():
    a = user("ana")
    uid, h = query("SELECT id,password FROM users WHERE username='ana'")[0]
    url = "/restablecer/" + m.signer.dumps([uid, m.stamp(h)])
    c = client()
    r = post(c, url, password=PW2)
    assert r.status_code == 302
    assert get(a, "/tareas", follow=False).status_code == 302
    assert get(c, url, follow=False).status_code == 400
    assert login(client(), "ana", PW2).status_code == 302


def test_cambio_clave_invalida_enlace_de_recuperacion():
    c = user("ana")
    uid, h = query("SELECT id,password FROM users WHERE username='ana'")[0]
    url = "/restablecer/" + m.signer.dumps([uid, m.stamp(h)])
    assert post(c, "/cuenta/clave", actual=PW, nueva=PW2, confirmar=PW2).status_code == 302
    assert get(client(), url, follow=False).status_code == 400


def test_admin_panel_403_y_filtros_seguros():
    ana = user("ana")
    assert get(ana, "/admin/auditoria", follow=False).status_code == 403

    runner = m.app.test_cli_runner()
    res = runner.invoke(args=["crear-admin", "--usuario", "root", "--clave", PW])
    assert res.exit_code == 0, res.output
    admin = client()
    assert login(admin, "root").status_code == 302
    assert get(admin, "/admin/auditoria").status_code == 200

    html = get(admin, "/admin/auditoria?evento=login_ok").get_data(as_text=True)
    assert "login_ok" in html
    html = get(admin, "/admin/auditoria?usuario=%27%20OR%201%3D1%20--").get_data(as_text=True)
    assert "0</strong> evento(s)" in html


def test_tareas_filtros_metadatos_y_validacion():
    c = user("ana")
    ayer = (date.today() - timedelta(days=1)).isoformat()
    assert post(c, "/tareas", title="Comprar café", body="Tienda",
                status="pendiente", priority="baja", due_date=ayer).status_code == 302
    assert post(c, "/tareas", title="Informe", body="Universidad",
                status="completada", priority="alta", due_date="").status_code == 302

    html = get(c, "/tareas?q=caf%C3%A9&estado=pendiente&prioridad=baja&orden=limite").get_data(as_text=True)
    assert "Comprar café" in html and "Informe" not in html.split("Resultados")[-1]
    assert "Vencida" in html
    fila = query("SELECT title, status, priority, due_date FROM tasks ORDER BY id LIMIT 1")[0]
    assert fila["title"].startswith("gAAAA") and fila["status"] == "pendiente"
    assert fila["priority"] == "baja" and fila["due_date"] == ayer

    assert post(c, "/tareas", title="X", body="", status="inventado",
                priority="media", due_date="").status_code == 400
    assert post(c, "/tareas", title="X", body="", status="pendiente",
                priority="media", due_date="31/12/2026").status_code == 400


def test_migracion_de_base_antigua(tmp_path):
    vieja = tmp_path / "old.db"
    con = sqlite3.connect(vieja)
    con.executescript("""
    CREATE TABLE users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
      password TEXT NOT NULL, totp TEXT, fails INTEGER DEFAULT 0, locked REAL DEFAULT 0);
    CREATE TABLE tasks(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
      title TEXT NOT NULL, body TEXT NOT NULL);
    CREATE TABLE audit(id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP,
      user_id INTEGER, ip TEXT, event TEXT NOT NULL);
    INSERT INTO users(username,password) VALUES('viejo','hash');
    INSERT INTO tasks(user_id,title,body) VALUES(1,'x','y');
    """)
    con.commit()
    con.close()

    m.app.config["DB"] = str(vieja)
    m.init_db()
    cols_users = {r["name"] for r in query("PRAGMA table_info(users)")}
    cols_tasks = {r["name"] for r in query("PRAGMA table_info(tasks)")}
    assert {"role", "totp_last"} <= cols_users
    assert {"status", "priority", "due_date", "created_at", "updated_at"} <= cols_tasks
    tarea = query("SELECT status, priority FROM tasks")[0]
    assert tarea["status"] == "pendiente" and tarea["priority"] == "media"
    assert query("SELECT name FROM sqlite_master WHERE type='table' AND name='sessions'")


def test_claves_privadas_y_separadas(tmp_path):
    carpeta = tmp_path / "instance"
    k1 = load_key(carpeta, "session.key")
    k2 = load_key(carpeta, "data.key")
    assert k1 != k2
    assert (carpeta / "session.key").stat().st_mode & 0o777 == 0o600
    assert (carpeta / "data.key").stat().st_mode & 0o777 == 0o600
    assert carpeta.stat().st_mode & 0o777 == 0o700
    assert load_key(carpeta, "session.key") == k1


def test_error_500_no_filtra_detalles():
    c = user("ana")
    assert post(c, "/tareas", title="Normal", body="", status="pendiente",
                priority="media", due_date="").status_code == 302
    with m.app.app_context():
        m.db().execute("UPDATE tasks SET title='no-es-un-token-fernet'")
    m.app.config["TESTING"] = False
    try:
        r = c.get("/tareas", base_url=B)
        cuerpo = r.get_data(as_text=True)
        assert r.status_code == 500
        assert "Error 500" in cuerpo
        assert "Traceback" not in cuerpo and "InvalidToken" not in cuerpo
    finally:
        m.app.config["TESTING"] = True


def test_mensajes_genericos_contra_enumeracion():
    user("ana")
    a, b = client(), client()
    r1 = post(a, "/recuperar", username="ana")
    r2 = post(b, "/recuperar", username="no_existe")
    assert r1.status_code == r2.status_code == 200
    assert "Si la cuenta existe" in r1.get_data(as_text=True)
    assert "Si la cuenta existe" in r2.get_data(as_text=True)

    c1, c2 = client(), client()
    r1 = login(c1, "ana", "mala")
    r2 = login(c2, "no_existe", "mala")
    assert r1.status_code == r2.status_code == 200
    assert "Credenciales inválidas" in r1.get_data(as_text=True)
    assert "Credenciales inválidas" in r2.get_data(as_text=True)


def test_csp_sin_inline_y_cookie_host():
    c = client()
    r = get(c, "/")
    html = r.get_data(as_text=True)
    assert not re.search(r"<script(?![^>]*\bsrc=)", html)
    assert not re.search(r"\sstyle\s*=", html)
    assert not re.search(r"\son[a-z]+\s*=", html)
    csp = r.headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp and "unsafe-inline" not in csp
    cookie = r.headers["Set-Cookie"]
    assert cookie.startswith("__Host-st_session=")
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=Strict" in cookie
    assert "Path=/" in cookie


def test_cabeceras_del_laboratorio_aislamiento_y_server():
    # Correcciones de los hallazgos de ZAP y nmap en el laboratorio de hacking ético.
    r = get(client(), "/")
    assert r.headers["Cross-Origin-Opener-Policy"] == "same-origin"
    assert r.headers["Cross-Origin-Resource-Policy"] == "same-origin"
    assert r.headers["Cross-Origin-Embedder-Policy"] == "require-corp"
    # La cabecera Server la escribe el servidor HTTP, no Flask: se revisa el manejador.
    assert m.Manejador.version_string(None) == "SecureTask"


def test_secreto_totp_pendiente_no_viaja_en_claro():
    c = user("ana")
    html = get(c, "/2fa/activar").get_data(as_text=True)
    secreto = re.search(r"<code>([A-Z2-7]{16,})</code>", html).group(1)
    with c.session_transaction(base_url=B) as s:
        pendiente = s["nuevo_totp"]
    assert pendiente != secreto
    assert m.cipher.decrypt(pendiente.encode()).decode() == secreto


def test_logout_y_revocacion_de_la_sesion_actual():
    c = user("ana")
    h = sid_hash(c)
    r = logout(c)
    assert r.status_code == 302
    assert query("SELECT revoked FROM sessions WHERE id=?", (h,))[0][0] == 1
    assert get(c, "/tareas", follow=False).status_code == 302


def test_revocar_sesion_actual_cierra_el_cookie():
    c = user("ana")
    h = sid_hash(c)
    r = post(c, f"/cuenta/sesiones/{h}/revocar", token_path="/cuenta")
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    assert get(c, "/tareas", follow=False).status_code == 302


def test_regenerar_codigos_invalida_los_anteriores():
    c = user("ana")
    _, _, viejos = activate_2fa(c)
    r = post(c, "/cuenta/2fa/codigos", token_path="/cuenta", actual=PW)
    nuevos = re.findall(r"<code>([A-F0-9]{5}-[A-F0-9]{5})</code>",
                        r.get_data(as_text=True))
    assert r.status_code == 200 and len(nuevos) == 10
    assert set(viejos).isdisjoint(nuevos)

    logout(c)
    assert login(c, "ana").status_code == 302
    assert login_2fa(c, viejos[0]).status_code == 200   # viejo: inválido
    assert login_2fa(c, nuevos[0]).status_code == 302   # nuevo: válido


def test_xss_se_escapa_en_el_panel():
    c = user("ana")
    carga = "<script>alert(1)</script>"
    assert post(c, "/tareas", title=carga, body="<img src=x onerror=alert(2)>",
                status="pendiente", priority="media", due_date="").status_code == 302
    html = get(c, "/tareas").get_data(as_text=True)
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html
    assert "&lt;img src=x onerror=alert(2)&gt;" in html


def test_registro_duplicado_no_confirma_existencia():
    user("ana")
    c = client()
    r = register(c, "ana", "OtraClaveSegura456!")
    assert r.status_code == 200
    cuerpo = r.get_data(as_text=True)
    assert "No fue posible registrar esos datos." in cuerpo
    assert "ya existe" not in cuerpo.lower()
    assert query("SELECT COUNT(*) FROM users")[0][0] == 1


def test_paso_2fa_caduca():
    c = user("ana")
    activate_2fa(c)
    logout(c)
    assert login(c, "ana").status_code == 302
    with c.session_transaction(base_url=B) as s:
        s["pre_at"] = time.time() - 301
    assert get(c, "/2fa", follow=False).status_code == 302
