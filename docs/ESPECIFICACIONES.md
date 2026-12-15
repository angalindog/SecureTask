# SecureTask: especificación técnica y plan de pruebas
Introducción a la Criptografía y a la Seguridad de la Información. Integrantes: Andrés Felipe Galindo González, John Jairo Páez Albino y Camilo Andrés Medina Sánchez. Profesor: Jorge Eliecer Camargo Mendoza. Fecha: diciembre de 2026.

## 1. Objetivo y alcance
Gestor web de tareas personales usado como objeto de estudio para implementar y verificar RNF de seguridad.
Objetivos: proteger credenciales y datos, impedir accesos ajenos, dejar trazabilidad y demostrarlo con pruebas.
Fuera de alcance: despliegue público, alta disponibilidad, envío real de correo.

## 2. Arquitectura
    Navegador --HTTPS--> Flask: límite por IP -> CSRF -> sesión -> rutas -> SQLite
                                                   cabeceras      |-> audit (tabla y log)
    instance/: session.key (firma), data.key (cifrado), database.db, audit.log
Fronteras de confianza: navegador/servidor y aplicación/disco.

Tablas: users(id, username, password, totp, fails, locked), tasks(id, user_id, title, body), audit(id, at, user_id, ip, event).

## 3. Requisitos funcionales
RF01 registro; RF02 ingreso y salida; RF03 crear, ver, editar y eliminar tareas; RF04 activar 2FA con QR; RF05 recuperar contraseña; RF06 consultar actividad propia.

## 4. Requisitos no funcionales
Cada requisito agrupa controles que protegen lo mismo.

| ID | Requisito y criterio de aceptación | Dónde | OWASP 2025 | Pruebas |
|--|--|--|--|--|
|01|Datos protegidos con criptografía: hash scrypt con sal (12 a 128 caracteres); tareas y secreto TOTP cifrados con Fernet|register, reset, Fernet|A04|CP01, CP08|
|02|Entradas seguras: validación en servidor, escape de salida y SQL solo parametrizado|register, read_task, Jinja, app.py|A05|CP02, CP03|
|03|Control de acceso: solo tareas propias (404) y POST sin token CSRF responde 400|own_task, check_csrf|A01|CP04, CP05|
|04|Autenticación fuerte: 5 fallos bloquean 15 min, máximo 20 POST sensibles por minuto e IP (429) y TOTP opcional|fail, rate_limit, second_factor|A07|CP06, CP07, CP12|
|05|Conexión y sesión seguras: HTTPS, cabeceras, cookie protegida y sesión de 15 min|security.py|A02|CP09|
|06|Recuperación y auditoría: enlace firmado, 10 min, un solo uso; auditoría sin secretos|reset, audit|A07, A09|CP10, CP11|

## 5. Criptografía aplicada
| Necesidad | Mecanismo | Por qué |
|--|--|--|
|Contraseñas|scrypt con sal|Una vía y costoso de atacar por fuerza bruta|
|Datos en reposo|Fernet: AES-128-CBC + HMAC-SHA256|Confidencialidad e integridad|
|Sesión y enlaces|Firma HMAC|Detecta alteraciones; no cifra|
|2FA|TOTP (RFC 6238)|Código que cambia cada 30 s|
|Transporte|TLS autofirmado|Cifra, pero no acredita identidad ante terceros|

## 6. Modelo de amenazas (STRIDE)
| Amenaza | Ejemplo | Control |
|--|--|--|
|Suplantación|Adivinar contraseñas|RNF 04|
|Manipulación|Inyección, CSRF|RNF 02, 03|
|Repudio|Negar una acción|RNF 06|
|Divulgación|Robo de la base de datos|RNF 01|
|Denegación|Ráfaga de intentos|RNF 04 (parcial)|
|Elevación|Editar tarea ajena|RNF 03|

## 7. Casos de prueba
Automatizados: `python -m pytest -v`. "Obtenido" corresponde a la ejecución del 14 de diciembre de 2026 (36 pruebas aprobadas; salida en `evidencias/pytest.txt`).
| Caso | Entrada o acción | Esperado | Obtenido |
|--|--|--|--|
|CP01|Registrar y leer users|Hash scrypt|Empieza por `scrypt:`, 162 caracteres|
|CP02|Usuario `<x>`, clave corta|No se crea|No se crea|
|CP03|`ana' OR '1'='1' --`|No ingresa|No ingresa|
|CP04|Beto edita o borra tarea de Ana|404|404|
|CP05|POST sin token|400|400|
|CP06|5 claves erradas y luego la correcta|Sigue bloqueada|Ingreso rechazado|
|CP07|Ingresar con 2FA activo|Pide código|Redirige a `/2fa` sin abrir sesión|
|CP08|Leer tasks en SQLite|Texto cifrado|Título `gAAAAA...` (Fernet)|
|CP09|Inspeccionar respuesta|Cabeceras y cookie|CSP, HSTS y cookie `__Host-`|
|CP10|Registrar e ingresar|Eventos auditados|`registro` y `login_ok`|
|CP11|Reusar enlace de recuperación|400|400|
|CP12|21 intentos en un minuto|429|El intento 21 recibe 429|

## 8. Laboratorio de hacking ético (solo equipos propios)
Se hizo el 14 de diciembre de 2026 en una red de Docker aislada (`seclab`) con tres contenedores: la aplicación, un equipo atacante (`nicolaka/netshoot`: nmap, tcpdump, tshark) y OWASP ZAP. Comandos en el anexo del informe; salidas en `evidencias/laboratorio/`.
1. Red: `nmap -sV -p-` y `nmap --script ssl-enum-ciphers,ssl-cert`. Captura con tcpdump durante un ingreso y análisis con tshark (Wireshark) para verificar que todo viaja sobre TLS.
2. Web: escaneo base de OWASP ZAP; ataques manuales (inyección SQL, CSRF, IDOR, XSS, panel de administración, fuerza bruta y ráfaga) con `evidencias/scripts/lab_cliente.py`.
3. Sistema operativo: usuario y capacidades del proceso, puertos en escucha (`ss -tlnp`), permisos de `instance/` y si la aplicación puede modificar su código.
4. Base de datos: copia de database.db analizada sin la clave y luego con data.key (`evidencias/scripts/lab_bd.py`).
5. Dependencias: `pip-audit` dentro de la imagen.

| Hallazgo | Componente | Evidencia | Riesgo | Corrección | Repetición |
|--|--|--|--|--|--|
|H1 La cabecera Server revela Werkzeug 3.1.9 y Python 3.12.16|Red|nmap -sV, ZAP|Bajo|Manejador HTTP que responde solo `SecureTask`|nmap ya no identifica el servicio|
|H2 Faltan COOP, COEP y CORP|Web|ZAP|Bajo|Tres cabeceras en `security.py` y prueba nueva|ZAP sin la alerta|
|H3 El proceso puede modificar su propio código|SO|`touch /app/app.py`|Medio|Código de root; solo `instance/` es del usuario|Permiso denegado|
|H4 pip 25.0.1 con 6 vulnerabilidades conocidas|SO (imagen)|pip-audit|Bajo|Actualizar pip en el Dockerfile|Sin vulnerabilidades|
|H5 El CAPTCHA aritmético se resuelve con un script|Web|Fuerza bruta|Medio|Aceptado: el bloqueo y el límite por IP detienen el ataque|Clave correcta rechazada tras el bloqueo|
|H6 Con data.key y la base se descifran las tareas|BD|Copia de la base|Alto|Aceptado: permisos 0600/0700 y no entregar instance/|Permisos verificados|

## 9. Limitaciones
Servidor de desarrollo con certificado autofirmado; el límite por IP y los CAPTCHA viven en memoria y no detienen un ataque distribuido; el bloqueo permite bloquear a terceros; las claves están junto a los datos (H6); los códigos de recuperación tienen 40 bits; el enlace de recuperación aparece en la consola.

## 10. Reparto de la exposición
| Persona | Diapositivas |
|--|--|
|Andrés Felipe Galindo González|1 a 4 y cierre (11 y 12)|
|John Jairo Páez Albino|5 a 7|
|Camilo Andrés Medina Sánchez|8 a 10|

Exposición (10 min): guion en `GUION.md` y diapositivas en `PRESENTACION.pptx` (y `.pdf`).
