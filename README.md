# SecureTask

Gestor web de tareas personales en Flask, hecho como proyecto final de **Introducción a la
Criptografía y a la Seguridad de la Información** (Universidad Nacional de Colombia, 2026-2).

Integrantes: Andrés Felipe Galindo González, John Jairo Páez Albino y Camilo Andrés Medina Sánchez.
Profesor: Jorge Eliecer Camargo Mendoza.

Sobre la aplicación implementamos seis requisitos no funcionales de seguridad, cada uno con sus casos
de prueba, y al final hicimos un laboratorio de hacking ético contra nuestro propio sistema.

## Entregables

| Archivo | Contenido |
|--|--|
| `docs/INFORME.docx` y `.pdf` | Informe completo, en la plantilla de trabajos de la UNAL |
| `docs/PRESENTACION.pptx` y `.pdf` | Diapositivas, en la plantilla institucional verde; el guion va en las notas |
| `docs/GUION.md` | Guion de la exposición para los tres integrantes |
| `docs/PREGUNTAS.md` | Preguntas probables y respuestas |
| `docs/ESPECIFICACIONES.md` | Especificación técnica, plan de pruebas y hallazgos del laboratorio |
| `docs/evidencias/` | Salida de las pruebas, capturas y resultados del laboratorio |

El informe y las diapositivas están en Times New Roman.

## Qué tiene

- Registro e ingreso con contraseñas de 12 a 128 caracteres guardadas con scrypt y sal.
- Segundo factor TOTP opcional, con protección contra la reutilización de códigos y diez códigos de
  recuperación de un solo uso.
- Tareas con estado, prioridad y fecha límite; título y descripción cifrados con Fernet (AES-128-CBC y
  HMAC-SHA256).
- Sesiones de servidor que vencen a los 15 minutos de inactividad y se pueden revocar.
- Recuperación de contraseña con un enlace firmado, válido 10 minutos y de un solo uso.
- Token CSRF en todo POST, cabeceras de seguridad, cookie `__Host-` y solo HTTPS.
- Bloqueo de la cuenta tras cinco fallos, CAPTCHA tras tres fallos desde una IP y límite de 20 POST
  por minuto e IP.
- Auditoría sin datos secretos y panel de administración con filtros.

## Requisitos e instalación

Python 3.10 o superior (probado con 3.12).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

En Windows se activa el entorno con `.venv\Scripts\Activate.ps1`.

La aplicación queda en **https://127.0.0.1:5000**. El certificado es autofirmado, así que el navegador
muestra una advertencia. No funciona por HTTP, porque la cookie `__Host-` exige HTTPS.

Al primer arranque se crean en `instance/` las claves (`session.key` y `data.key`), la base
`database.db` y el registro `audit.log`. Esa carpeta no se sube al repositorio ni se entrega. Si se
pierde `data.key`, las tareas cifradas no se pueden recuperar.

Para crear un administrador (no hay credenciales en el código):

```bash
flask --app app crear-admin --usuario admin_demo
```

## Pruebas

```bash
python -m pytest -v
```

Son 36 pruebas: los 12 casos de prueba de los requisitos (`tests/test_security.py`) y 24 de los controles que
agregamos después (`tests/test_hardening.py`). La última ejecución está en
`docs/evidencias/pytest.txt`.

## Docker

```bash
docker compose up --build -d          # https://localhost:5000
docker compose exec securetask flask --app app crear-admin --usuario admin_demo
docker compose down                   # docker compose down -v borra también la base y las claves
```

La imagen corre con un usuario sin privilegios que solo puede escribir en `instance/`. Es para
demostración: usa el servidor de desarrollo de Flask y TLS autofirmado.

## Laboratorio de hacking ético

Se hizo en una red de Docker aislada, contra nuestro propio contenedor: nmap, captura de tráfico con
tshark (Wireshark), OWASP ZAP, ataques manuales, revisión del sistema operativo y robo simulado de la
base de datos. Los scripts están en `docs/evidencias/scripts/` (`lab_cliente.py`, `lab_bd.py`), las
salidas en `docs/evidencias/laboratorio/` y el análisis en la sección 7 del informe. Encontramos seis
hallazgos; corregimos cuatro y dejamos dos documentados como riesgos aceptados.

## Estructura

```text
app.py              rutas, base de datos, 2FA, tareas y administración
security.py         claves, CSRF, cabeceras y login_required
templates/, static/ interfaz (sin CDN ni código en línea)
tests/              pruebas automatizadas
docs/               informe, diapositivas, guion, preguntas y evidencias
```

## Limitaciones

- Servidor de desarrollo de Flask y certificado autofirmado; en producción haría falta un servidor
  WSGI detrás de un proxy con un certificado válido.
- El límite por IP y los CAPTCHA viven en memoria; no detienen un ataque distribuido.
- La clave de cifrado está junto a la base de datos.
- El correo de recuperación es simulado: el enlace se imprime en la consola.
