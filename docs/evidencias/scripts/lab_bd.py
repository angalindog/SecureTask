"""Laboratorio de base de datos: qué ve alguien que se roba database.db.

    python lab_bd.py <copia/database.db>                 sin la clave de cifrado
    python lab_bd.py <copia/database.db> <copia/data.key> además con data.key

Solo se usa contra copias del contenedor del laboratorio. Las copias se borran al terminar.
"""
import sqlite3
import sys

bd = sqlite3.connect(sys.argv[1])
bd.row_factory = sqlite3.Row

print("users (usuario, inicio del hash, longitud):")
for u in bd.execute("SELECT username, password FROM users ORDER BY id"):
    print(f"   {u['username']:<10} {u['password'][:30]}...  ({len(u['password'])} car.)")

print("tasks (dueño, título tal como está guardado):")
filas = bd.execute("SELECT t.id, u.username, t.title FROM tasks t "
                   "JOIN users u ON u.id = t.user_id ORDER BY t.id").fetchall()
for t in filas:
    print(f"   #{t['id']} {t['username']:<9} {t['title'][:44]}...")

print("sessions (id guardado):")
for s in bd.execute("SELECT id FROM sessions LIMIT 2"):
    print(f"   {s['id'][:32]}...  ({len(s['id'])} car. = SHA-256 del sid)")

print("audit (últimos eventos de ana_lab):")
for a in bd.execute("SELECT a.at, a.event FROM audit a JOIN users u ON u.id = a.user_id "
                    "WHERE u.username = 'ana_lab' ORDER BY a.id DESC LIMIT 4"):
    print(f"   {a['at']}  {a['event']}")

if len(sys.argv) > 2:
    from cryptography.fernet import Fernet

    f = Fernet(open(sys.argv[2], "rb").read().strip())
    print("\nCon data.key también robada, los títulos se descifran:")
    for t in filas:
        print(f"   #{t['id']} {t['username']:<9} {f.decrypt(t['title'].encode()).decode()}")
