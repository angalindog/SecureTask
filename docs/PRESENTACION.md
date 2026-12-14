# SecureTask · Presentación

**Formato:** 16:9 · **Diapositivas:** 10 · **Duración:** 5 minutos · **Equipo:** 3 personas

Archivo editable: `PRESENTACION.pptx`. Esta versión en Markdown sirve como respaldo,
guion visual y fuente para regenerar la presentación con `build_presentacion.py`.

Paleta: verde profundo `#0B3D38`, verde `#0B5F57`, menta `#E6F2EF`, ámbar `#B45309`,
fondo claro `#F7F8F4`. Sin recursos externos: todas las imágenes son reales y locales.

---

## Diapositiva 1 · Portada

**Texto principal**

- SecureTask
- Gestor de tareas personales con seguridad desde el diseño
- Informe técnico · Fases 1–5
- Integrantes: [Nombre 1] · [Nombre 2] · [Nombre 3]
- Diciembre de 2026 · Docente: [Nombre] · [Institución]

**Indicadores laterales:** 12 requisitos no funcionales · 35 pruebas correctas · 0 secretos entregados.

**Nota del expositor:** no leer la portada. Saludar, presentar al equipo y pasar al problema.

---

## Diapositiva 2 · Una tarea también es un sistema de confianza

**Mensaje:** una aplicación sencilla concentra credenciales, datos personales, sesiones y recuperación.

| Qué protegemos | Qué falla sin controles | Nuestra regla |
|--|--|--|
| Credenciales y segundo factor | Contraseñas en texto claro | Ningún control se considera terminado sin prueba o evidencia |
| Tareas: título y descripción | SQL concatenado e IDOR | Cinco fases: arranque, endurecimiento, producto, identidad, documentación |
| Sesiones activas | POST sin CSRF y XSS | Lo no ejecutado se declara como no ejecutado |
| Trazabilidad | Sesiones eternas, mensajes que enumeran, errores con trazas | — |

**Franja inferior:** 5 fases · una regla: cada control tiene prueba automatizada o evidencia real.

**Nota:** explicar que el proyecto no es solo “programar una app”, sino demostrar que resiste.

---

## Diapositiva 3 · Arquitectura: cuatro capas y una frontera de confianza

**Imagen:** `evidencias/arquitectura.png` (diagrama real, también en SVG).

**Bullets**

- **Cliente:** HTML semántico, CSS y JavaScript propios; sin CDN ni código en línea.
- **Flask:** CSRF, cabeceras, límite de peticiones, sesión y reglas de negocio.
- **SQLite:** usuarios, tareas, sesiones, códigos, auditoría e intentos.
- **instance/:** claves, base y log; fuera del repositorio y del ZIP.

**Nota:** señalar la frontera navegador/servidor y la frontera aplicación/disco. Las claves
no viajan al cliente.

---

## Diapositiva 4 · 12 RNF, 12 pruebas: la seguridad se demuestra

**Tarjetas**

| RNF | Control | Detalle |
|--|--|--|
| 01 | scrypt con sal | longitud 12–128 |
| 02 | validación y escape | sin HTML confiable |
| 03 | SQL parametrizado | también en filtros |
| 04 | solo tareas propias | las ajenas dan 404 |
| 05 | CSRF en todo POST | SameSite=Strict |
| 06 | 5 fallos → 15 min | bloqueo temporal |
| 07 | TOTP + anti-replay | RFC 6238 |
| 08 | Fernet en reposo | tareas y secreto TOTP |
| 09 | HTTPS y sesión 15 min | cookie __Host- |
| 10 | auditoría sin secretos | panel con rol |
| 11 | reset de un solo uso | enlace de 10 min |
| 12 | 20 POST/min → 429 | CAPTCHA tras 3 fallos |

**Pie:** resultado de la entrega: 35 passed · 12 pruebas originales conservadas · 23 añadidas.

**Nota:** no leer las 12 tarjetas; decir que cada fila está enlazada a una prueba y a una
salida real en `docs/evidencias/`.

---

## Diapositiva 5 · Fase 3: de la lista a una herramienta usable y accesible

**Imagen:** `capturas/03-tareas-escritorio-claro.png`.

**Bullets**

- **Tareas con contexto:** estado, prioridad y fecha límite; marca de vencida.
- **Búsqueda y filtros:** texto, estado, prioridad y orden; migración de bases antiguas.
- **Responsive real:** 1280 px y 360 px sin desbordamiento horizontal.
- **Claro y oscuro:** preferencia persistente y respeto del sistema.
- **Accesibilidad:** contraste AA medido (mínimo 6.36:1), teclado y “Saltar al contenido”.
- **Sin CDN:** CSP estricta, JavaScript y CSS solo del propio origen.

**Nota:** aclarar que la búsqueda se hace en memoria porque título y cuerpo están cifrados.

---

## Diapositiva 6 · Identidad en capas, no una sola puerta

**Flujo:** 1 · Clave → 2 · TOTP → 3 · Sesión → 4 · Revocación

**Tarjetas**

- **TOTP con anti-replay:** RFC 6238, ventana ±30 s y `totp_last`; un código usado no sirve dos veces.
- **10 códigos de recuperación:** SHA-256, un solo uso; regenerarlos invalida los anteriores.
- **Cambio de clave autenticado:** exige la clave actual y revoca las demás sesiones.
- **Sesiones de servidor:** sid aleatorio; en la base solo su SHA-256. Expiran a los 15 min y se revocan.

**Franja:** el cliente nunca decide el rol: se lee de la base. El sid en claro solo vive en la cookie.

**Nota:** destacar que el 2FA es opcional y que el sistema no depende solo de la contraseña.

---

## Diapositiva 7 · Administración, abuso y despliegue verificable

**Imagen:** `capturas/07-admin-escritorio.png`.

**Bullets**

- **Rol admin en la base:** un usuario normal recibe 403 en `/admin/auditoria`.
- **Auditoría filtrable:** usuario, evento, IP y rango de fechas, con SQL parametrizado.
- **Sin secretos en el panel:** eventos, usuario, IP y fecha; nunca claves ni códigos.
- **CAPTCHA tras 3 fallos/IP:** respuesta aritmética solo en memoria del servidor.
- **Límite de abuso:** 20 POST sensibles por minuto e IP → 429.
- **Docker real:** usuario sin privilegios, login y panel dentro del contenedor.

**Pastillas:** `uid=999 · no root` · `build + run reales`.

**Nota:** mencionar que el administrador ve auditoría, no las tareas de los usuarios.

---

## Diapositiva 8 · Resultados reales, no diapositivas aspiracionales

**Métricas**

- **35/35** pruebas correctas · `35 passed`.
- **6.36:1** contraste mínimo AA · umbral 4.5:1.
- **1280/360** px sin desborde · claro y oscuro.
- **0** errores de consola · Chromium headless.

**Miniaturas reales**

- `capturas/04-tareas-escritorio-oscuro.png` · modo oscuro persistente.
- `capturas/11-captcha-movil-360.png` · móvil 360 px + CAPTCHA.
- `capturas/10-captcha-escritorio.png` · CAPTCHA tras tres fallos.

**Nota:** decir que las capturas se generaron con Playwright contra el servidor HTTPS real,
no son montajes.

---

## Diapositiva 9 · Lo ejecutado y lo no ejecutado, sin inventar

| Ejecutado y registrado | No ejecutado en este entorno |
|--|--|
| `ss`: solo 127.0.0.1:5000 en escucha | `nmap`: no instalado |
| `openssl`: TLS autofirmado válido un año | OWASP ZAP: no instalado |
| `curl`: CSP, HSTS, no-store y cookie __Host- | Wireshark/tcpdump: sin permisos |
| `pip-audit`: sin vulnerabilidades conocidas | No se simulan capturas ni salidas |
| SQLite: `integrity_check = ok` | — |
| Docker: build, run, login y panel con uid=999 | — |

**Hallazgo destacado:** en NTFS/WSL los `chmod` no se reflejan y `stat` muestra 777. En POSIX,
la prueba confirma `0600` para claves y `0700` para `instance/`. Se documenta, no se oculta.

**Nota:** esta diapositiva demuestra honestidad académica; no pedir disculpas por ella.

---

## Diapositiva 10 · Seguridad demostrable, límites declarados

**Tres aprendizajes**

1. **Defensa en capas:** el hash no evita el robo de sesión; el CSRF no evita el XSS.
2. **Probar es medir:** 35 pruebas, navegador real, base inspeccionada y contenedor.
3. **Declarar límites:** TLS autofirmado, servidor de desarrollo, estado en memoria y correo simulado.

**Trabajo futuro:** PostgreSQL, Gunicorn y proxy TLS; Redis para límites y sesiones;
WebAuthn/passkeys; claves en KMS/HSM; SAST/DAST y monitorización.

**Cierre:** “La seguridad no es una función: es una propiedad del sistema.” Gracias · ¿preguntas?

**Nota:** terminar mirando al público, no a la pantalla. Dejar la diapositiva 10 mientras
responden las preguntas.

---

## Cómo regenerar la presentación

```bash
python docs/build_presentacion.py
```

Requiere `python-pptx` y Pillow. Las rutas de las imágenes son relativas a `docs/`;
si se mueve el proyecto completo, se regenera sin cambios.
