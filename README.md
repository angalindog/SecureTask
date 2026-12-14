# SecureTask

Gestor web de tareas personales con seguridad desde el diseño. Proyecto académico de
**Introducción a la Criptografía y a la Seguridad de la Información**.

El objetivo no es solo que la aplicación funcione: cada control de seguridad tiene una
prueba automatizada o una evidencia de navegador real. La entrega final incluye informe,
diapositivas, guion de exposición y preguntas probables.

---

## 1. Estado de la entrega

| Fase | Contenido | Estado |
|--|--|--|
| 1 | Puesta en marcha, revisión del código original y auditoría inicial | Completada |
| 2 | Endurecimiento: claves, CSRF, cabeceras, sesiones, errores, auditoría | Completada |
| 3 | Tareas con estado/prioridad/fecha, búsqueda, filtros, migración y rediseño UI | Completada |
| 4 | 2FA con códigos de recuperación, cambio de clave, sesiones revocables, admin, CAPTCHA, Docker | Completada |
| 5 | Informe, diapositivas, guion de 5 minutos y preguntas frecuentes | Completada |

Pruebas automatizadas: **35 casos, 35 correctos** (`35 passed`). Las 12 pruebas originales
se conservan; la CP07 se adaptó para leer el secreto TOTP pendiente cifrado, sin eliminar
la verificación de 2FA. Se añadieron 23 pruebas de endurecimiento.

---

## 2. Requisitos

- Python 3.10 o superior (probado con 3.12.3).
- pip y venv.
- Navegador moderno.
- Opcional: Docker Desktop con contenedores Linux.

No se usan CDN, fuentes remotas ni scripts en línea. La interfaz funciona sin conexión a
Internet una vez instalada.

---

## 3. Instalación y ejecución

### Linux / macOS / WSL

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Abrir **https://127.0.0.1:5000**. El certificado es autofirmado: el navegador mostrará
una advertencia, algo esperado en el laboratorio. No usar HTTP: la cookie `__Host-` exige
HTTPS y el servidor solo habla TLS.

Al primer arranque se crean en `instance/`:

- `session.key` (firma de la cookie de sesión),
- `data.key` (cifrado Fernet de tareas y secretos TOTP),
- `database.db` (SQLite),
- `audit.log` (eventos sin secretos).

Esos archivos **no se versionan ni se entregan**. Si se pierden las claves, los datos
cifrados no se pueden recuperar: es el comportamiento correcto de un cifrado en reposo.

### Crear un administrador

No hay credenciales de administrador en el código. Se crean por consola:

```bash
flask --app app crear-admin --usuario admin_demo --clave 'UnaClaveLargaDe12+'
```

También se puede omitir `--clave` para que la consola la pida de forma oculta y con
confirmación. El comando crea el usuario o lo promueve a `admin` si ya existe.

---

## 4. Funcionalidades

### Autenticación y cuenta

- Registro con usuario validado y contraseña de 12 a 128 caracteres.
- Hash de contraseña con **scrypt + sal** (Werkzeug).
- Login con mensajes genéricos para no confirmar si un usuario existe.
- Bloqueo de 15 minutos tras 5 fallos.
- **CAPTCHA aritmético** después de 3 fallos de login desde la misma IP en 15 minutos.
  La respuesta vive solo en memoria del servidor; la cookie únicamente guarda un nonce.
- **2FA TOTP** opcional (RFC 6238) con QR y secreto mostrado una vez.
- Protección anti-replay: se guarda el último paso TOTP usado; un código no sirve dos veces.
- **10 códigos de recuperación** de un solo uso, guardados como SHA-256, mostrados una vez.
- Cambio de contraseña autenticado, con verificación de la clave actual.
- Recuperación de contraseña con enlace firmado de 10 minutos y un solo uso.
- Sesiones de servidor con identificador aleatorio; en la base solo se guarda su SHA-256.
- Expiración por 15 minutos de inactividad, rotación al iniciar sesión, cierre de sesión y
  revocación remota de otras sesiones desde “Mi cuenta”.
- Panel de actividad propia y panel de auditoría para administradores.

### Tareas

- Crear, listar, editar y eliminar solo las tareas propias (las ajenas responden 404).
- Título y descripción **cifrados con Fernet** (AES-128-CBC + HMAC-SHA256).
- Estado: pendiente, en progreso, completada.
- Prioridad: baja, media, alta.
- Fecha límite con marca visual de “Vencida”.
- Búsqueda por texto (en memoria, porque el contenido está cifrado) y filtros por estado,
  prioridad y orden (recientes, fecha límite, prioridad).
- Migración automática de bases de datos de la versión inicial.

### Interfaz

- Diseño responsive comprobado a **1280 px y 360 px**, sin desbordamiento horizontal.
- Modo claro/oscuro persistente y respeto de la preferencia del sistema.
- Contraste **WCAG AA** verificado con mediciones reales en el navegador.
- Navegación por teclado, enlace “Saltar al contenido”, foco visible y `aria-*` donde aplica.
- Mensajes de éxito y error diferenciados, con `role="status"` / `role="alert"`.
- Indicador de fortaleza de contraseña y botón mostrar/ocultar (mejora progresiva).
- Sin CDN ni estilos/scripts en línea; CSP estricta.

### Administración

- Rol `admin` consultado en la base de datos, no en la cookie.
- Panel `/admin/auditoria` con filtros por usuario, evento, IP y rango de fechas.
- Las consultas usan parámetros; los filtros no concatenan entrada.
- El panel muestra eventos, no contraseñas, códigos ni secretos.

---

## 5. Seguridad y trazabilidad con los RNF

| RNF | Control implementado | Evidencia |
|--|--|--|
| 01 | scrypt con sal; longitud 12–128 | `test_cp01_hash`, CP02, registro real |
| 02 | Validación en servidor; escape de Jinja | CP02, `test_xss_se_escapa_en_el_panel` |
| 03 | SQL siempre parametrizado | CP03, filtros del panel admin |
| 04 | Tareas propias; ajenas 404 | CP04, revocación de sesión ajena 404 |
| 05 | CSRF en todo POST; `SameSite=Strict` | CP05, `test_csp_sin_inline_y_cookie_host` |
| 06 | 5 fallos → 15 minutos | CP06 |
| 07 | TOTP opcional, anti-replay, códigos de rescate | CP07, `test_totp_no_se_puede_reutilizar`, `test_codigos_recuperacion...` |
| 08 | Tareas y secreto TOTP cifrados con Fernet | CP08, `test_secreto_totp_pendiente_no_viaja_en_claro`, base real |
| 09 | HTTPS, cabeceras, cookie `__Host-`, sesión 15 min y revocación | CP09, `test_sesion_expira_por_inactividad`, `test_revocar_sesion...` |
| 10 | Auditoría sin secretos + panel admin | CP10, `test_admin_panel_403_y_filtros_seguros` |
| 11 | Enlace firmado 10 min, un solo uso, invalida sesiones | CP11, `test_reset_revoca_sesiones_y_token_un_solo_uso` |
| 12 | 20 POST sensibles/minuto/IP → 429 | CP12, CAPTCHA tras 3 fallos |

Controles adicionales: migración segura, permisos `0700/0600` de `instance/`, errores 500
sin trazas, mensajes genéricos contra enumeración, paso previo al 2FA con caducidad de 5
minutos, revocación de sesiones al cambiar/restablecer la clave y códigos de recuperación
regenerables solo con la clave actual.

---

## 6. Pruebas

### Suite automatizada

```bash
python -m pytest -v
```

Resultado real de la entrega:

```text
35 passed in 15.74s
```

Archivos:

- `tests/test_security.py`: 12 casos originales CP01–CP12.
- `tests/test_hardening.py`: 23 casos añadidos (TOTP, recuperación, CAPTCHA, sesiones,
  cambio de clave, admin, migración, claves, errores, enumeración, CSP, XSS, etc.).

La salida completa está en `docs/evidencias/pytest.txt`.

### Evidencia de navegador real

Se ejecutó Chromium headless (Playwright) contra el servidor HTTPS real:

- Registro, fortaleza, mostrar/ocultar, mensajes y responsive 360 px.
- Tareas con metadatos, búsqueda y filtros.
- Modo oscuro persistente y medición de contraste AA en claro y oscuro.
- Navegación por teclado (primer Tab = saltar al contenido) y consola sin errores.
- Activación de 2FA, rechazo de replay, código de recuperación de un solo uso.
- Cambio de clave: la anterior falla, la nueva funciona, las otras sesiones se revocan.
- CAPTCHA mostrado tras 3 fallos y login correcto al resolverlo.
- Panel de administración real con auditoría.

Los registros están en `docs/evidencias/navegador.txt`,
`docs/evidencias/navegador-seguridad.txt` y `docs/evidencias/navegador-capturas.txt`.
Las capturas están en `docs/evidencias/capturas/`.

### Evidencia de base de datos

`docs/evidencias/entorno-base.txt` muestra, sin secretos:

- prefijo `scrypt:` y longitud del hash de contraseña,
- títulos de tareas con prefijo `gAAAA...` (Fernet),
- `sessions.id` de 64 caracteres (SHA-256 del sid),
- `recovery_codes.code_hash` de 64 caracteres,
- columnas migradas y tablas creadas.

---

## 7. Docker (opcional)

El `Dockerfile` usa `python:3.12-slim`, instala dependencias y ejecuta la app con un
usuario sin privilegios (`securetask`). `docker-compose.yml` publica el puerto 5000 y
persiste `instance/` en un volumen.

```bash
docker compose up --build -d
# Abrir https://localhost:5000 (certificado autofirmado)
docker compose exec securetask flask --app app crear-admin --usuario admin_demo
docker compose logs -f
docker compose down          # conserva el volumen
docker compose down -v       # borra también claves y base
```

La construcción y una prueba real de login/panel dentro del contenedor están registradas
en `docs/evidencias/docker-build.txt` y `docs/evidencias/docker-run.txt`. La app escucha
en `0.0.0.0` solo dentro del contenedor; el `Dockerfile` define `SECURETASK_HOST`.

> Docker es una comodidad de demostración, no un despliegue de producción: sigue usando
> el servidor de desarrollo de Flask y TLS autofirmado.

---

## 8. Estructura

```text
SecureTask/
├── app.py                     # rutas, esquema, migración, 2FA, admin, tareas
├── security.py                # claves, CSRF, login_required, cabeceras
├── requirements.txt
├── README.md
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── templates/                 # Jinja: auth, tareas, cuenta, admin, errores...
├── static/
│   ├── style.css              # responsive, claro/oscuro, AA
│   ├── app.js                 # tema, fuerza, mostrar/ocultar, confirmación
│   └── favicon.svg
├── tests/
│   ├── test_security.py       # 12 CP originales
│   └── test_hardening.py      # 23 pruebas añadidas
└── docs/
    ├── ESPECIFICACIONES.md    # especificación de laboratorio
    ├── INFORME.md / .pdf      # informe académico
    ├── PRESENTACION.md / .pptx
    ├── GUION.md               # guion de 5 minutos para 3 personas
    ├── PREGUNTAS.md           # preguntas probables y respuestas
    └── evidencias/            # capturas, logs, diagrama
```

No se entregan: `.venv/`, `instance/`, `__pycache__/`, `.pytest_cache/`, claves ni base
de datos.

---

## 9. Limitaciones y trabajo futuro

- Servidor de desarrollo Flask; para producción: Gunicorn/Waitress tras un proxy TLS real.
- SQLite y estructuras en memoria (`hits`, `captchas`) son adecuadas para el laboratorio;
  en multi-proceso harían falta Redis/PostgreSQL.
- El límite por IP no detiene un ataque distribuido; el bloqueo de cuenta puede usarse
  para denegar servicio a un usuario concreto.
- El correo de recuperación es simulado: el enlace se imprime en la consola.
- Las claves viven junto a la base; un atacante con acceso a todo `instance/` puede
  descifrar. En producción: KMS/HSM, copias de seguridad cifradas y separación de roles.
- TLS autofirmado no autentica al servidor ante terceros; en producción, certificado de
  una CA y HSTS con dominio real.
- Mejoras deseables: WebAuthn/passkeys, verificación de breaches, CAPTCHA con prueba de
  trabajo, monitorización y pruebas de carga.

---

## 10. Documentos de la fase 5

- `docs/INFORME.md` y `docs/INFORME.pdf`: informe con portada, arquitectura, RNF, amenazas,
  pruebas, laboratorio y conclusiones.
- `docs/PRESENTACION.md` y `docs/PRESENTACION.pptx`: 9 diapositivas.
- `docs/GUION.md`: guion cronometrado de 5 minutos para tres expositores.
- `docs/PREGUNTAS.md`: preguntas probables del profesor con respuestas breves.
- `docs/evidencias/arquitectura.svg` y `.png`: diagrama de arquitectura.
