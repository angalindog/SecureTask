<div class="cover">
<p class="cover-kicker">Introducción a la Criptografía y a la Seguridad de la Información</p>
<h1 class="cover-title">SecureTask</h1>
<p class="cover-subtitle">Gestor de tareas personales con seguridad desde el diseño</p>
<p class="cover-line">Informe técnico · Fases 1–5</p>
<table class="cover-data">
<tr><th>Integrantes</th><td>[Nombre y apellidos 1] · [Nombre y apellidos 2] · [Nombre y apellidos 3]</td></tr>
<tr><th>Docente</th><td>[Nombre del docente]</td></tr>
<tr><th>Institución</th><td>[Institución]</td></tr>
<tr><th>Fecha</th><td>Diciembre de 2026</td></tr>
<tr><th>Entrega</th><td>Código, pruebas, informe, diapositivas, guion y evidencias</td></tr>
</table>
<p class="cover-note">Las credenciales, claves, bases de datos y el directorio <code>instance/</code> no forman parte de la entrega. Las capturas y registros incluidos no contienen secretos reales.</p>
</div>

<!-- TOC -->

## Resumen ejecutivo

SecureTask es un gestor web de tareas personales desarrollado como objeto de estudio para aplicar y verificar controles de seguridad. El proyecto partió de una aplicación Flask funcional y se trabajó en cinco fases: puesta en marcha, auditoría y endurecimiento, rediseño funcional y de interfaz, incorporación de controles avanzados y documentación académica.

El resultado es una aplicación que permite registrarse, iniciar sesión con segundo factor TOTP, recuperar el acceso con códigos de un solo uso, gestionar tareas con estado, prioridad y fecha límite, buscar y filtrar, revisar la actividad propia, revocar sesiones y administrar la auditoría desde un panel con rol. La interfaz es responsive desde 360 px, tiene modo claro/oscuro, navegación por teclado y contraste WCAG AA verificado con mediciones reales.

La seguridad se apoya en capas: TLS, cookie `__Host-` con `Secure`/`HttpOnly`/`SameSite=Strict`, CSRF en todo POST, sesiones de servidor con identificador hasheado y expiración por inactividad, scrypt para contraseñas, Fernet para datos en reposo, TOTP con anti-replay, códigos de recuperación hasheados, bloqueo temporal, CAPTCHA, límite de peticiones, auditoría sin secretos y errores que no filtran trazas.

**Resultados verificables:** 35 pruebas automatizadas, 35 correctas (`35 passed in 15.74s`); 12 requisitos no funcionales cubiertos y trazados; pruebas de navegador real con Chromium en 1280 px y 360 px, modo claro/oscuro, contraste mínimo medido de 6.36:1, consola sin errores y flujos completos de 2FA, recuperación, cambio de clave y CAPTCHA; construcción y ejecución real de la imagen Docker con usuario sin privilegios y login contra el contenedor.

**Conclusión principal:** los objetivos académicos se cumplen. Las limitaciones se documentan de forma explícita: servidor de desarrollo, TLS autofirmado, estado en memoria para límites y CAPTCHA, correo simulado y claves almacenadas junto a la base. Ninguna de ellas se oculta ni se presenta como si estuviera resuelta.

---

## 1. Introducción

### 1.1 Contexto y problema

Un gestor de tareas parece una aplicación sencilla, pero concentra decisiones de seguridad relevantes: credenciales, datos personales, sesiones, recuperación de acceso y trazabilidad. Una implementación ingenua suele cometer errores clásicos: contraseñas en texto claro, SQL concatenado, ausencia de CSRF, sesiones que nunca caducan, mensajes que revelan si un usuario existe o errores que muestran trazas y rutas internas.

El proyecto se plantea como un laboratorio controlado: construir una aplicación útil, someterla a una auditoría y demostrar cada corrección con una prueba. No se busca un producto comercial ni un despliegue público, sino un caso de estudio defendible académicamente.

### 1.2 Objetivos

**Objetivo general:** diseñar, implementar y verificar un gestor de tareas web que proteja credenciales, datos y sesiones, impida accesos ajenos y deje trazabilidad de los eventos relevantes.

**Objetivos específicos:**

1. Poner en marcha la aplicación original y establecer una línea base de pruebas.
2. Auditar la superficie de ataque y corregir los hallazgos sin debilitar los requisitos existentes.
3. Incorporar metadatos de tareas, búsqueda, filtros y migración de bases existentes.
4. Rediseñar la interfaz con criterios de usabilidad, accesibilidad y responsive.
5. Añadir 2FA, códigos de recuperación, cambio de contraseña autenticado, sesiones revocables, rol de administrador, auditoría filtrable y CAPTCHA.
6. Demostrar cada control con pruebas automatizadas y evidencia real de navegador, base de datos y contenedor.
7. Producir informe, diapositivas, guion de exposición y preguntas probables.

### 1.3 Alcance

**Dentro del alcance:** aplicación Flask, SQLite, interfaz web, autenticación, 2FA, recuperación, tareas, sesiones, auditoría, panel admin, pruebas, Docker de demostración y documentación.

**Fuera del alcance:** despliegue público, alta disponibilidad, envío real de correo, integración con proveedores externos, aplicación móvil nativa, cumplimiento normativo formal y auditoría de terceros.

### 1.4 Metodología

Se trabajó por fases, con una regla: **ningún cambio de seguridad se considera terminado sin una prueba o una evidencia reproducible**. Para cada fase se entregaron archivos completos, árbol actualizado, comandos y resumen de cambios. La auditoría se apoyó en el modelo STRIDE, en los RNF de la especificación y en pruebas de caja negra y caja blanca:

- pruebas de integración con el cliente de Flask (`pytest`),
- recorridos reales en Chromium headless con Playwright,
- inspección de la base SQLite sin exponer secretos,
- verificación de cabeceras, TLS, puertos y permisos,
- auditoría de dependencias con `pip-audit`,
- construcción y ejecución de la imagen Docker.

### 1.5 Reparto del trabajo

| Persona | Responsabilidad principal | Evidencia |
|--|--|--|
| [Persona 1] | Backend, autenticación, 2FA, sesiones y pruebas | `app.py`, `security.py`, `tests/` |
| [Persona 2] | Interfaz, accesibilidad, responsive y pruebas de navegador | `templates/`, `static/`, capturas |
| [Persona 3] | Auditoría, laboratorio, Docker y documentación | `docs/`, `Dockerfile`, evidencias |

Los nombres se completan en la portada antes de la entrega. La exposición de 5 minutos está repartida en tres bloques de aproximadamente 100 segundos (ver `GUION.md`).

---

## 2. Arquitectura y diseño

### 2.1 Vista general

![Diagrama de arquitectura de SecureTask](evidencias/arquitectura.png)

La aplicación sigue una arquitectura en capas:

1. **Cliente:** HTML semántico, CSS propio y JavaScript sin CDN ni código en línea. La CSP solo permite recursos del propio origen.
2. **Servidor Flask:** middleware de seguridad (CSRF, cabeceras, límite de peticiones, validación de sesión), vistas y reglas de negocio, y una capa de criptografía aplicada.
3. **Persistencia SQLite:** usuarios, tareas, sesiones, códigos de recuperación, auditoría e intentos de login.
4. **`instance/`:** claves, base de datos y log de auditoría. Es un directorio privado, fuera del repositorio y de la entrega.

### 2.2 Flujo de una petición

Para una petición autenticada típica:

1. El navegador conecta por **HTTPS**; el servidor de laboratorio usa un certificado autofirmado.
2. Flask aplica el **límite de 20 POST sensibles por minuto e IP** (RNF12) y valida el **token CSRF** en todo POST (RNF05).
3. Se comprueba la **sesión de servidor**: el sid enviado en la cookie se hashea y se busca en `sessions`; se rechaza si está revocado o si superó 15 minutos de inactividad (RNF09).
4. La vista aplica **control de acceso**: solo tareas propias (RNF04), rol de administrador consultado en la base para el panel (no en la cookie).
5. Los datos se leen o escriben con **SQL parametrizado** (RNF03). Título, descripción y secreto TOTP se descifran con Fernet solo en memoria (RNF08).
6. La respuesta lleva **cabeceras de seguridad** y `Cache-Control: no-store`; los eventos relevantes se registran en `audit` y `audit.log` sin secretos (RNF10).

### 2.3 Modelo de datos

| Tabla | Campos principales | Protección |
|--|--|--|
| `users` | `id`, `username`, `password`, `totp`, `totp_last`, `fails`, `locked`, `role` | Hash scrypt; TOTP cifrado con Fernet; `totp_last` para anti-replay |
| `tasks` | `id`, `user_id`, `title`, `body`, `status`, `priority`, `due_date`, `created_at`, `updated_at` | `title` y `body` cifrados; metadatos en claro para filtrar |
| `sessions` | `id`, `user_id`, `created`, `last_seen`, `ip`, `user_agent`, `revoked` | `id` = SHA-256 del sid; el sid en claro solo vive en la cookie |
| `recovery_codes` | `id`, `user_id`, `code_hash`, `used`, `created` | SHA-256; un solo uso |
| `audit` | `id`, `at`, `user_id`, `ip`, `event` | Sin contraseñas, códigos ni secretos |
| `login_attempts` | `id`, `ip`, `at`, `username` | Alimenta CAPTCHA y límites; se limpia al iniciar sesión |

**Decisión deliberada:** los metadatos (`status`, `priority`, `due_date`) se guardan en claro porque se usan para filtrar y ordenar. El contenido sensible (título y descripción) sí se cifra. Esta separación se documenta como un compromiso consciente: un atacante con la base pero sin `data.key` no lee las tareas, aunque puede inferir cuántas hay y sus fechas.

### 2.4 Claves y separación de secretos

- `session.key`: firma la cookie de sesión (itsdangerous/Flask).
- `data.key`: clave Fernet para tareas y secretos TOTP.
- Son claves distintas: comprometer la firma de sesión no descifra los datos.
- `load_key()` crea las claves con `O_EXCL` (evita carreras), intenta `0600` para archivos y `0700` para la carpeta.
- La entrega no incluye `instance/`. Si se pierden las claves, los datos cifrados no se recuperan; es el comportamiento esperado.

### 2.5 Decisiones de diseño

| Decisión | Alternativa descartada | Motivo |
|--|--|--|
| Sesiones de servidor con sid hasheado | Cookie firmada con todos los datos | Permite revocar en servidor y no confiar en el cliente |
| Fernet para datos en reposo | AES “a mano” | Evita errores de nonce/modo; incluye integridad |
| TOTP estándar | Código por correo | No depende de un proveedor externo y es verificable |
| Códigos de recuperación hasheados | Guardarlos en claro | Si se filtra la base, no sirven para entrar |
| CAPTCHA aritmético propio | reCAPTCHA | Sin CDN, sin fuga de datos a terceros y accesible |
| Estado en memoria para límites y CAPTCHA | Redis | Suficiente para un laboratorio de un proceso; limitación documentada |
| Sin CDN | jQuery/Bootstrap remotos | CSP estricta, privacidad y funcionamiento sin Internet |

---

## 3. Requisitos no funcionales

La especificación original define 12 RNF. La tabla siguiente los relaciona con la implementación y con la prueba que los verifica.

| RNF | Criterio de aceptación | Implementación | Prueba / evidencia | Estado |
|--|--|--|--|--|
| 01 | Hash scrypt con sal; 12–128 caracteres | `generate_password_hash`, validación en registro/reset | `test_cp01_hash`, `test_cp02_validacion` | Cumplido |
| 02 | Validación en servidor y escape de salida | Validadores, Jinja autoescape, sin el filtro `safe` | `test_cp02_validacion`, `test_xss_se_escapa_en_el_panel` | Cumplido |
| 03 | SQL solo parametrizado | Consultas con `?`; filtros admin con parámetros | `test_cp03_sql_injection` | Cumplido |
| 04 | Acceso solo a tareas propias (404) | `own_task` filtra por `user_id` | `test_cp04_control_acceso` | Cumplido |
| 05 | POST sin CSRF responde 400 | `check_csrf` global + `SameSite=Strict` | `test_cp05_csrf` | Cumplido |
| 06 | 5 fallos bloquean 15 min | `fail()` con `fails`/`locked` | `test_cp06_bloqueo` | Cumplido |
| 07 | TOTP opcional | `pyotp`, QR, verificación y anti-replay | `test_cp07_2fa`, `test_totp_no_se_puede_reutilizar` | Cumplido |
| 08 | Tareas y secreto TOTP cifrados | Fernet; secreto pendiente cifrado en cookie | `test_cp08_cifrado_en_reposo`, `test_secreto_totp_pendiente_no_viaja_en_claro` | Cumplido |
| 09 | HTTPS, cabeceras, cookie y sesión 15 min | TLS, CSP/HSTS, `__Host-`, sesiones de servidor | `test_cp09_cabeceras`, `test_sesion_expira_por_inactividad`, `test_revocar_sesion_en_servidor_y_ajena_404` | Cumplido |
| 10 | Auditoría sin secretos | `audit()` + log; panel admin | `test_cp10_auditoria`, `test_admin_panel_403_y_filtros_seguros` | Cumplido |
| 11 | Enlace firmado, 10 min, un solo uso | itsdangerous + huella del hash + revocación | `test_cp11_recuperacion_un_solo_uso`, `test_reset_revoca_sesiones_y_token_un_solo_uso` | Cumplido |
| 12 | 20 POST sensibles/min/IP → 429 | `rate_limit` con ventana de 60 s | `test_cp12_limite_por_ip` | Cumplido |

### 3.1 Controles destacados

**Contraseñas.** Se usa el esquema por defecto de Werkzeug, basado en scrypt con sal. No se almacena la contraseña ni una versión reversible. El login compara con `check_password_hash`; si el usuario no existe, se compara contra un hash ficticio (`DUMMY`) para reducir la diferencia de tiempos y no facilitar la enumeración.

**Cifrado en reposo.** Fernet combina AES-128-CBC con HMAC-SHA256. Cada valor incluye su propio nonce y su etiqueta de integridad; si un dato se altera, el descifrado falla y la aplicación responde 500 sin mostrar detalles. Los títulos de tareas reales empiezan por `gAAAA...` en SQLite, como se muestra en la evidencia.

**Segundo factor.** El secreto TOTP se genera con `pyotp`, se muestra una vez y se guarda cifrado. La verificación admite ±30 s de desfase de reloj, pero guarda el paso usado en `totp_last`; un código ya utilizado se rechaza. El paso previo al 2FA caduca en 5 minutos y no abre sesión: solo guarda `pre` y `pre_at` en la cookie firmada.

**Códigos de recuperación.** Son 10 códigos de 40 bits, con formato `ABCDE-FGHIJ`. Se guardan como SHA-256 y se consumen con un `UPDATE ... WHERE used=0`, lo que garantiza un solo uso incluso con intentos concurrentes. Regenerarlos invalida los anteriores y exige la contraseña actual.

**Sesiones.** El sid es aleatorio (`secrets.token_urlsafe(32)`); en la base solo se guarda su SHA-256. Al iniciar sesión se rota el identificador (anti-fijación). La sesión caduca a los 15 minutos de inactividad y puede revocarse desde “Mi cuenta”. Cambiar la contraseña revoca las demás sesiones; restablecerla revoca todas. El logout revoca la sesión actual.

**CSRF y cabeceras.** Todo POST exige un token de sesión comparado con `hmac.compare_digest`. La cookie usa el prefijo `__Host-`, lo que obliga a `Secure`, `Path=/` y ausencia de `Domain`. La CSP no permite `unsafe-inline` ni orígenes externos; no hay scripts ni estilos en línea. Se añaden HSTS, `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy` y `Permissions-Policy`.

**Fuerza bruta y abuso.** Tras 5 fallos, la cuenta se bloquea 15 minutos. Tras 3 fallos de login desde una IP en 15 minutos, se muestra un CAPTCHA aritmético cuya respuesta vive solo en memoria del servidor y cuyo nonce se ata a la sesión y a la IP. Además, hay un límite de 20 POST sensibles por minuto e IP. Son defensas complementarias, no sustitutos de un WAF o de un sistema distribuido.

**Auditoría y administración.** Cada evento relevante se guarda con usuario, IP y nombre de evento, sin secretos. El panel `/admin/auditoria` exige sesión y rol `admin` leído de la base; un usuario normal recibe 403. Los filtros por usuario, evento, IP y fechas usan parámetros. El administrador se crea por CLI, no con credenciales embebidas.

**Migración.** `init_db()` crea el esquema si no existe y comprueba `PRAGMA table_info` para añadir columnas a bases antiguas (`totp_last`, `role`, `status`, `priority`, `due_date`, `created_at`, `updated_at`). La prueba de migración parte de una base con el esquema original y verifica que los datos sobreviven con valores por defecto.

---

## 4. Modelo de amenazas

### 4.1 Activos y actores

**Activos:** contraseñas, tareas (título y descripción), secretos TOTP, códigos de recuperación, sesiones, eventos de auditoría, claves `session.key`/`data.key`, disponibilidad del servicio y reputación del usuario.

**Actores:** visitante anónimo, usuario autenticado, administrador, atacante de red, atacante con acceso al disco o a una copia de la base, y usuario legítimo que comete errores.

### 4.2 Tabla STRIDE

| Amenaza | Ejemplo concreto | Control aplicado | Riesgo residual |
|--|--|--|--|
| Suplantación | Fuerza bruta o credenciales filtradas | scrypt, bloqueo, CAPTCHA, 2FA opcional, rate limit | Credenciales reutilizadas en otros sitios; 2FA es opcional |
| Manipulación | Inyección SQL, CSRF, XSS | SQL parametrizado, CSRF, autoescape, CSP | Un fallo nuevo en una dependencia o en una plantilla |
| Repudio | Negar haber creado o borrado una tarea | Auditoría con usuario, IP y evento | El atacante con acceso total a la base puede alterar la auditoría |
| Divulgación | Robo de `database.db` | scrypt, Fernet, hash de sid y códigos | Si también roba `data.key`, descifra las tareas |
| Denegación | Ráfaga de logins o bloqueo de una cuenta | Rate limit, CAPTCHA, bloqueo temporal | Ataque distribuido; el bloqueo puede usarse contra un usuario |
| Elevación | Editar una tarea ajena o entrar al panel admin | `own_task`, rol en base, 403 | Un admin comprometido tiene acceso a la auditoría |

### 4.3 Escenarios y mitigaciones

1. **Robo de la base de datos sin las claves.** El atacante obtiene hashes scrypt, títulos cifrados, secretos TOTP cifrados, hashes de sid y hashes de códigos. No obtiene contraseñas ni tareas en claro. *Mitigación:* cifrado en reposo y separación de claves. *Residual:* metadatos y patrones de uso.
2. **Robo de la base y de `data.key`.** El cifrado ya no protege. *Mitigación:* no entregar `instance/`, permisos privados, separar claves en producción (KMS/HSM). *Residual:* compromiso total de confidencialidad.
3. **CSRF.** Un sitio malicioso envía un POST a nombre del usuario. *Mitigación:* token CSRF + `SameSite=Strict` + CSP. *Residual:* XSS podría leer el token; por eso se evita el HTML no confiable.
4. **XSS.** Una tarea contiene `<script>`. *Mitigación:* autoescape de Jinja, CSP sin `unsafe-inline`, pruebas con carga maliciosa. *Residual:* una vulnerabilidad en el navegador o una plantilla futura con `|safe`.
5. **IDOR.** Beto cambia el id de una tarea de Ana. *Mitigación:* `WHERE id=? AND user_id=?`; respuesta 404 para no confirmar existencia. *Residual:* ninguno conocido en el código actual.
6. **Replay de TOTP.** Un atacante observa un código y lo reutiliza. *Mitigación:* `totp_last` y ventana ±30 s; el código usado se rechaza. *Residual:* un código observado antes de usarse sigue siendo válido hasta 30 s.
7. **Fijación de sesión.** El atacante impone un sid antes del login. *Mitigación:* `session.clear()` y nuevo sid al autenticar; prueba de rotación. *Residual:* robo posterior de la cookie.
8. **Robo de cookie.** Un malware lee la cookie. *Mitigación:* `HttpOnly`, `Secure`, `SameSite=Strict`, TLS, caducidad, revocación. *Residual:* el malware puede actuar dentro de la sesión mientras esté viva.
9. **Enumeración de usuarios.** Mensajes distintos para usuario existente/inexistente. *Mitigación:* mensajes genéricos, hash ficticio, auditoría genérica. *Residual:* diferencias de tiempo de red o de base.
10. **Fuerza bruta distribuida.** Muchas IPs prueban contraseñas. *Mitigación:* bloqueo por cuenta, CAPTCHA y límite por IP. *Residual:* un botnet evade el límite por IP; haría falta riesgo adaptativo.
11. **Elevación a admin.** Un usuario intenta `/admin/auditoria`. *Mitigación:* rol en base, `admin_required`, 403 auditado; creación por CLI. *Residual:* compromiso de la cuenta admin.
12. **Fuga por errores.** Una excepción muestra una traza con rutas y SQL. *Mitigación:* manejadores 400/403/404/413/429/500 con mensaje genérico; prueba que verifica que no aparece `Traceback` ni `InvalidToken`. *Residual:* logs internos siguen existiendo y deben protegerse.

### 4.4 Limitaciones del modelo

El modelo no cubre ataques físicos, compromises del sistema operativo, del navegador o de Docker Desktop, ni un adversario con acceso simultáneo a la base y a las claves. Tampoco pretende demostrar resistencia a un ataque de denegación distribuido real. Estas limitaciones se declaran para no confundir un laboratorio académico con un sistema en producción.

---

## 5. Pruebas y evidencias

### 5.1 Estrategia

La suite combina:

- **12 pruebas originales** (`tests/test_security.py`, CP01–CP12), conservadas en su intención. La CP07 se adaptó para descifrar el secreto TOTP pendiente desde la cookie firmada, sin eliminar la comprobación de 2FA.
- **23 pruebas añadidas** (`tests/test_hardening.py`) para los controles nuevos y los hallazgos de la auditoría.
- **Pruebas de navegador reales** con Chromium headless y Playwright, contra HTTPS.
- **Inspección de base de datos** sin imprimir secretos.
- **Laboratorio** de puertos, TLS, cabeceras, dependencias, permisos y contenedor.

### 5.2 Resultado de la suite

```text
platform linux -- Python 3.12.3, pytest-9.2.0
collected 35 items
...
35 passed in 15.74s
```

La salida completa está en `docs/evidencias/pytest.txt`. No se eliminó ninguna prueba original ni se relajó un RNF para obtener el resultado.

### 5.3 Casos originales CP01–CP12

| Caso | Acción | Resultado esperado | Obtenido |
|--|--|--|--|
| CP01 | Registrar y leer `users` | Hash scrypt | `password` empieza por `scrypt:`, 162 caracteres |
| CP02 | Usuario `<x>`, clave corta | No se crea | 0 usuarios; validación rechaza |
| CP03 | `ana' OR '1'='1' --` | No ingresa | 200, sin sesión; consulta parametrizada |
| CP04 | Beto edita/borra tarea de Ana | 404 | 404 en edición y borrado |
| CP05 | POST sin token | 400 | 400 |
| CP06 | 5 claves erradas y luego la correcta | Sigue bloqueada | Login correcto rechazado durante el bloqueo |
| CP07 | Ingresar con 2FA activo | Pide código | Redirección a `/2fa`; sin código no hay sesión |
| CP08 | Leer `tasks` en SQLite | Texto cifrado | Título `gAAAAAB...` |
| CP09 | Inspeccionar respuesta | Cabeceras y cookie | CSP/HSTS y cookie `__Host-` con flags |
| CP10 | Registrar e ingresar | Eventos auditados | `registro` y `login_ok` presentes |
| CP11 | Reusar enlace de recuperación | 400 | 400 al segundo uso |
| CP12 | 21 intentos en un minuto | 429 | El intento 21 responde 429 |

### 5.4 Pruebas añadidas

| # | Prueba | Qué verifica |
|--|--|--|
| 1 | `test_totp_no_se_puede_reutilizar` | Rechazo de replay y aceptación del paso siguiente |
| 2 | `test_codigos_recuperacion_un_solo_uso_y_hash` | Hash de 64 caracteres, un solo uso, código alternativo |
| 3 | `test_captcha_tras_tres_fallos_y_respuesta_solo_servidor` | CAPTCHA tras 3 fallos, nonce en sesión, respuesta no viaja al cliente |
| 4 | `test_cambio_clave_revoca_otras_sesiones` | Cambio autenticado y revocación de las demás sesiones |
| 5 | `test_revocar_sesion_en_servidor_y_ajena_404` | Revocación remota y 404 para sesión ajena |
| 6 | `test_sesion_expira_por_inactividad` | Expiración a los 15 minutos |
| 7 | `test_rotacion_de_sesion_al_entrar` | Nuevo sid al autenticar |
| 8 | `test_reset_revoca_sesiones_y_token_un_solo_uso` | Reset invalida sesiones y enlace |
| 9 | `test_cambio_clave_invalida_enlace_de_recuperacion` | La huella del hash invalida el enlace |
| 10 | `test_admin_panel_403_y_filtros_seguros` | 403 para usuario, filtros parametrizados, admin por CLI |
| 11 | `test_tareas_filtros_metadatos_y_validacion` | Búsqueda/filtros, Fernet, fechas y rechazo de valores inválidos |
| 12 | `test_migracion_de_base_antigua` | Migración de esquema y valores por defecto |
| 13 | `test_claves_privadas_y_separadas` | Claves distintas y permisos `0600`/`0700` en POSIX |
| 14 | `test_error_500_no_filtra_detalles` | Sin trazas ni `InvalidToken` en la respuesta |
| 15 | `test_mensajes_genericos_contra_enumeracion` | Mismo mensaje para usuario existente/inexistente |
| 16 | `test_csp_sin_inline_y_cookie_host` | Sin scripts/estilos inline, CSP estricta, cookie `__Host-` |
| 17 | `test_secreto_totp_pendiente_no_viaja_en_claro` | El secreto pendiente está cifrado en la cookie |
| 18 | `test_logout_y_revocacion_de_la_sesion_actual` | Logout revoca la sesión en servidor |
| 19 | `test_revocar_sesion_actual_cierra_el_cookie` | Revocar la sesión actual redirige al login |
| 20 | `test_regenerar_codigos_invalida_los_anteriores` | Nuevos códigos, viejos inválidos |
| 21 | `test_xss_se_escapa_en_el_panel` | Cargas `<script>` e `<img onerror>` se escapan |
| 22 | `test_registro_duplicado_no_confirma_existencia` | Mensaje genérico al duplicar usuario |
| 23 | `test_paso_2fa_caduca` | El paso previo al 2FA caduca a los 5 minutos |

### 5.5 Evidencia de navegador

Se ejecutó Chromium headless contra `https://127.0.0.1:5000` con un contexto real, no con el cliente de pruebas de Flask.

| Comprobación | Resultado real |
|--|--|
| Responsive 1280 px | Sin desbordamiento horizontal en registro, tareas, cuenta y admin |
| Responsive 360 px | Sin desbordamiento en registro, tareas y CAPTCHA |
| Contraste WCAG AA | Mínimo medido 6.36:1 (umbral AA: 4.5:1); texto principal 14.29:1 en claro y 16.24:1 en oscuro |
| Modo oscuro | Cambio, persistencia tras recargar y botón con texto correcto |
| Teclado | Primer Tab al enlace “Saltar al contenido”; Enter enfoca `main#contenido` |
| Consola | Sin errores de JavaScript |
| Filtros | 1 de 4 tareas con búsqueda + estado + prioridad |
| 2FA | Activación, 10 códigos, replay rechazado, paso siguiente aceptado, recuperación de un solo uso |
| Cambio de clave | Clave anterior falla, nueva funciona, sesiones revocadas |
| CAPTCHA | Aparece tras 3 fallos y permite entrar al resolverlo |

Las capturas principales son:

![Pantalla de ingreso](evidencias/capturas/08-ingreso-escritorio.png)

![Tareas en modo claro](evidencias/capturas/03-tareas-escritorio-claro.png)

![Tareas en modo oscuro](evidencias/capturas/04-tareas-escritorio-oscuro.png)

![Vista móvil de 360 px](evidencias/capturas/06-tareas-movil-360.png)

![Segundo factor](evidencias/capturas/09-segundo-factor.png)

![CAPTCHA tras tres fallos](evidencias/capturas/10-captcha-escritorio.png)

![Panel de auditoría](evidencias/capturas/07-admin-escritorio.png)

Los registros completos están en `docs/evidencias/navegador.txt`, `navegador-seguridad.txt` y `navegador-capturas.txt`.

### 5.6 Evidencia de base de datos

La inspección se hizo con SQL, sin imprimir contraseñas, ciphertexts completos ni códigos. Resultados reales:

| Comprobación | Resultado |
|--|--|
| Hash de contraseña | Prefijo `scrypt:`, 162 caracteres |
| Título de tarea | Prefijo `gAAAAAB...` (Fernet) |
| Secreto TOTP de `ana_ui` | 140 caracteres de ciphertext (no se imprime el valor) |
| `sessions.id` | 64 caracteres (SHA-256), nunca el sid en claro |
| `recovery_codes.code_hash` | 64 caracteres; filas `used=1` y `used=0` |
| Migración | Columnas `role`, `totp_last`, `status`, `priority`, `due_date`, `created_at`, `updated_at` |
| Integridad | `PRAGMA integrity_check` = `ok`; sin violaciones de claves foráneas |

La salida está en `docs/evidencias/entorno-base.txt`.

### 5.7 Evidencia de Docker

La imagen se construyó con Docker Desktop (motor Linux) y se ejecutó en el puerto 5050 para no chocar con el servidor local:

- Imagen `securetask-demo` construida correctamente.
- Contenedor `Up`, puerto `0.0.0.0:5050->5000/tcp`.
- HTTPS responde 200 con CSP/HSTS y cookie `__Host-`.
- `docker run --rm securetask-demo id` → `uid=999(securetask)`, no root.
- Login real contra el contenedor y acceso al panel de auditoría con 200.

Los registros están en `docs/evidencias/docker-build.txt` y `docs/evidencias/docker-run.txt`. La configuración de Compose se validó con `docker compose config`.

### 5.8 Laboratorio de seguridad

| Comprobación | Herramienta | Resultado | Estado |
|--|--|--|--|
| Puertos en escucha | `ss -tlnp` | Solo `127.0.0.1:5000` | Ejecutado |
| Certificado TLS | `openssl s_client` | Autofirmado, `CN=*`, válido 1 año | Ejecutado |
| Cabeceras | `curl -k -D -` | CSP, HSTS, X-Frame-Options, Referrer-Policy, Permissions-Policy, `no-store` | Ejecutado |
| Integridad SQLite | `PRAGMA integrity_check` | `ok`, sin violaciones | Ejecutado |
| Dependencias | `pip-audit --local` | Sin vulnerabilidades conocidas | Ejecutado |
| Contenedor sin root | `docker run ... id` | `uid=999(securetask)` | Ejecutado |
| Permisos POSIX | `stat` | `777` en el sistema NTFS de la entrega; `0600/0700` en ext4 (probado en tests) | Hallazgo |
| Escaneo de puertos | `nmap` | No instalado en el entorno | No ejecutado |
| Escaneo web | OWASP ZAP | No instalado en el entorno | No ejecutado |
| Captura de tráfico | Wireshark/tcpdump | No disponible / sin permisos | No ejecutado |

**Hallazgo del laboratorio:** en `/mnt/d` (NTFS vía WSL) los `chmod` de `instance/` no se reflejan y `stat` muestra `777`. En un sistema de archivos POSIX, la prueba `test_claves_privadas_y_separadas` confirma `0600` para las claves y `0700` para la carpeta. Para un despliegue real se debe usar ext4/POSIX o ACLs de Windows, y no entregar `instance/`. Este hallazgo no se oculta: se documenta como limitación del entorno de desarrollo.

No se presentan resultados de ZAP, nmap o Wireshark porque no se ejecutaron. El procedimiento propuesto está en la especificación y puede reproducirse en un equipo con esas herramientas.

### 5.9 Trazabilidad y reproducibilidad

Cada prueba puede ejecutarse de forma independiente con:

```bash
python -m pytest -v
python -m pytest tests/test_hardening.py::test_totp_no_se_puede_reutilizar -v
```

Las pruebas usan una base temporal (`tmp_path`) y no tocan la base real. El servidor de navegador se levantó con `python app.py`; los scripts de evidencia están documentados en `docs/evidencias/` y en el README. Las capturas se generaron con Chromium, no se editaron a mano.

---

## 6. Conclusiones

### 6.1 Cumplimiento de objetivos

1. **Puesta en marcha:** la aplicación original se ejecutó y se estableció una línea base de 12 pruebas.
2. **Auditoría y endurecimiento:** se corrigieron claves, CSRF, cabeceras, sesiones, errores, enumeración y auditoría, con pruebas para cada cambio.
3. **Funcionalidad:** las tareas incorporan estado, prioridad, fecha, búsqueda, filtros y migración; la interfaz se rediseñó con responsive, temas y accesibilidad.
4. **Controles avanzados:** 2FA con recuperación, cambio de clave, sesiones revocables, rol admin, panel de auditoría y CAPTCHA.
5. **Entrega:** informe, 9 diapositivas, guion de 5 minutos para tres personas y preguntas probables.

Los 12 RNF están implementados y trazados a pruebas. La suite termina con **35/35**. Las pruebas de navegador confirman los flujos completos y la accesibilidad básica. Docker se construyó y se probó con login real.

### 6.2 Aprendizajes

- La seguridad es **defensa en capas**: ninguna medida aislada es suficiente. El hash no evita el robo de sesión; el CSRF no evita el XSS; el cifrado no evita una clave comprometida.
- **Probar no es solo ejecutar**: hay que medir, capturar y distinguir lo ejecutado de lo propuesto. El hallazgo de permisos en NTFS es un ejemplo de por qué la evidencia real importa.
- **El cliente no es confiable**: la validación de longitud, los roles y los límites se aplican en servidor; el JavaScript solo mejora la experiencia.
- **La gestión de claves es el punto más delicado**: separar `session.key` y `data.key` ayuda, pero un atacante con ambas y la base compromete todo.
- **Documentar límites es parte de la seguridad**: TLS autofirmado, servidor de desarrollo, estado en memoria y correo simulado se declaran; no se presentan como producción.

### 6.3 Trabajo futuro

- Migrar a PostgreSQL y a un servidor WSGI (Gunicorn/Waitress) tras un proxy TLS real.
- Mover límites, CAPTCHA y sesiones a Redis para soportar varios procesos.
- Añadir WebAuthn/passkeys y verificación de contraseñas filtradas.
- Correo real con enlaces de un solo uso y notificaciones de nuevos inicios de sesión.
- Gestión de claves con KMS/HSM, copias cifradas y separación de roles.
- Monitorización, alertas y pruebas de carga; análisis SAST/DAST en CI.
- Auditoría con encadenamiento de hashes o almacenamiento append-only para detectar manipulación.

---

## 7. Bibliografía

1. OWASP Foundation. *OWASP Top 10:2021*. https://owasp.org/Top10/
2. OWASP Foundation. *OWASP Application Security Verification Standard (ASVS)*. https://owasp.org/www-project-application-security-verification-standard/
3. OWASP Foundation. *Password Storage Cheat Sheet*, *Session Management Cheat Sheet*, *CSRF Prevention Cheat Sheet*. https://cheatsheetseries.owasp.org/
4. NIST. *SP 800-63B: Digital Identity Guidelines — Authentication and Lifecycle Management*. https://pages.nist.gov/800-63-3/sp800-63b.html
5. IETF. *RFC 6238: TOTP: Time-Based One-Time Password Algorithm*. https://www.rfc-editor.org/rfc/rfc6238
6. IETF. *RFC 4226: HOTP: An HMAC-Based One-Time Password Algorithm*. https://www.rfc-editor.org/rfc/rfc4226
7. Pallets Projects. *Flask Documentation*. https://flask.palletsprojects.com/
8. Pallets Projects. *Werkzeug Security Utilities*. https://werkzeug.palletsprojects.com/en/stable/utils/
9. Python Cryptographic Authority. *cryptography: Fernet*. https://cryptography.io/en/latest/fernet/
10. PyOTP. *Python One-Time Password Library*. https://pyauth.github.io/pyotp/
11. W3C. *Web Content Accessibility Guidelines (WCAG) 2.2*. https://www.w3.org/TR/WCAG22/
12. SQLite. *SQLite Documentation*. https://www.sqlite.org/docs.html

---

## Anexo A. Comandos de reproducción

```bash
# Instalación
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Pruebas
python -m pytest -v

# Servidor de laboratorio
python app.py
# https://127.0.0.1:5000

# Administrador (sin credenciales en el código)
flask --app app crear-admin --usuario admin_demo --clave 'UnaClaveLargaDe12+'

# Docker
docker compose up --build -d
docker compose exec securetask flask --app app crear-admin --usuario admin_demo
docker compose down
```

## Anexo B. Archivos de evidencia

| Archivo | Contenido |
|--|--|
| `docs/evidencias/pytest.txt` | Salida completa de las 35 pruebas |
| `docs/evidencias/navegador.txt` | Responsive, contraste, teclado y consola |
| `docs/evidencias/navegador-seguridad.txt` | 2FA, recuperación, cambio de clave y CAPTCHA |
| `docs/evidencias/navegador-capturas.txt` | Capturas adicionales y responsive |
| `docs/evidencias/entorno-base.txt` | Versiones y evidencia SQL sin secretos |
| `docs/evidencias/laboratorio.txt` | Puertos, TLS, cabeceras, integridad, auditoría de dependencias |
| `docs/evidencias/docker-build.txt` | Construcción de la imagen |
| `docs/evidencias/docker-run.txt` | Ejecución, login y panel en el contenedor |
| `docs/evidencias/arquitectura.svg` / `.png` | Diagrama de arquitectura |
| `docs/evidencias/capturas/` | 11 capturas reales de la interfaz |

## Anexo C. Declaración de honestidad académica

Las capturas, salidas de pruebas y registros corresponden a ejecuciones reales en el entorno descrito. Los resultados de herramientas no disponibles (nmap, ZAP, Wireshark) se marcan como **no ejecutados** y no se simulan. Las credenciales de ejemplo usadas durante las pruebas no se incluyen en la entrega ni protegen datos reales. La base de datos, las claves y los logs de `instance/` se excluyen deliberadamente.
