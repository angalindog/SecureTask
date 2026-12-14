import re, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).parents[1]))
import app as m

B = "https://localhost"
PW = "ClaveSegura123!"

@pytest.fixture(autouse=True)
def fresh(tmp_path):
    m.app.config.update(TESTING=True, DB=str(tmp_path / "t.db"))
    m.init_db()
    m.hits.clear()

def post(c, url, **data):
    c.get("/registro", base_url=B)
    with c.session_transaction(base_url=B) as s:
        data["csrf"] = s["csrf"]
    return c.post(url, data=data, base_url=B)

def user(name):
    c = m.app.test_client()
    post(c, "/registro", username=name, password=PW)
    post(c, "/", username=name, password=PW)
    return c

def query(sql):
    with m.app.app_context():
        return m.db().execute(sql).fetchall()

def test_cp01_hash():
    user("ana")
    assert query("SELECT password FROM users")[0][0].startswith("scrypt:")

def test_cp02_validacion():
    post(m.app.test_client(), "/registro", username="<x>", password="corta")
    assert not query("SELECT * FROM users")

def test_cp03_sql_injection():
    user("ana")
    r = post(m.app.test_client(), "/", username="ana' OR '1'='1' --", password="x")
    assert r.status_code == 200

def test_cp04_control_acceso():
    a, b = user("ana"), user("beto")
    post(a, "/tareas", title="privada", body="")
    assert b.get("/tareas/1/editar", base_url=B).status_code == 404
    assert post(b, "/tareas/1/eliminar").status_code == 404

def test_cp05_csrf():
    assert user("ana").post("/tareas", data={"title": "x"}, base_url=B).status_code == 400

def test_cp06_bloqueo():
    user("ana")
    c = m.app.test_client()
    for _ in range(5):
        post(c, "/", username="ana", password="mala")
    assert post(c, "/", username="ana", password=PW).status_code == 200

def test_cp07_2fa():
    c = user("ana")
    c.get("/2fa/activar", base_url=B)
    with c.session_transaction(base_url=B) as s:
        # El secreto pendiente viaja cifrado en la cookie firmada (auditoría).
        secret = m.cipher.decrypt(s["nuevo_totp"].encode()).decode()
    post(c, "/2fa/activar", code=m.pyotp.TOTP(secret).now())
    d = m.app.test_client()
    assert post(d, "/", username="ana", password=PW).location.endswith("/2fa")
    assert d.get("/tareas", base_url=B).status_code == 302

def test_cp08_cifrado_en_reposo():
    post(user("ana"), "/tareas", title="secreto", body="dato")
    assert query("SELECT title FROM tasks")[0][0].startswith("gAAAA")

def test_cp09_cabeceras():
    r = m.app.test_client().get("/", base_url=B)
    assert "Content-Security-Policy" in r.headers
    assert re.search("Secure.*HttpOnly.*SameSite=Strict", r.headers["Set-Cookie"])

def test_cp10_auditoria():
    user("ana")
    assert {"registro", "login_ok"} <= {r[0] for r in query("SELECT event FROM audit")}

def test_cp11_recuperacion_un_solo_uso():
    user("ana")
    uid, h = query("SELECT id,password FROM users")[0]
    url = "/restablecer/" + m.signer.dumps([uid, m.stamp(h)])
    c = m.app.test_client()
    assert post(c, url, password="OtraClaveSegura456").status_code == 302
    assert c.get(url, base_url=B).status_code == 400

def test_cp12_limite_por_ip():
    c = m.app.test_client()
    codes = [post(c, "/", username="x", password="y").status_code for _ in range(21)]
    assert codes[-1] == 429
