# SecureTask: especificación técnica y plan de pruebas
Introducción a la Criptografía y a la Seguridad de la Información. Integrantes: ______ Fecha: ______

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
| ID | Requisito y criterio de aceptación | Dónde | OWASP 2025 |
|--|--|--|--|
|01|Hash scrypt con sal; 12 a 128 caracteres|register, reset|A04|
|02|Validación en servidor y escape de salida|register, read_task, Jinja|A05|
|03|SQL solo parametrizado|app.py|A05|
|04|Acceso solo a tareas propias (404)|own_task|A01|
|05|POST sin token CSRF responde 400|check_csrf|A01|
|06|5 fallos bloquean 15 min|fail|A07|
|07|TOTP opcional|second_factor|A07|
|08|Tareas y secreto TOTP cifrados|Fernet|A04|
|09|HTTPS, cabeceras, cookie protegida, sesión 15 min|security.py|A02|
|10|Auditoría sin secretos|audit|A09|
|11|Enlace firmado, 10 min, un solo uso|reset|A07|
|12|Máximo 20 POST sensibles por minuto e IP (429)|rate_limit|A06|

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
|Suplantación|Adivinar contraseñas|RNF 06, 07, 12|
|Manipulación|Inyección, CSRF|RNF 02, 03, 05|
|Repudio|Negar una acción|RNF 10|
|Divulgación|Robo de la base de datos|RNF 01, 08|
|Denegación|Ráfaga de intentos|RNF 12 (parcial)|
|Elevación|Editar tarea ajena|RNF 04|

## 7. Casos de prueba
Automatizados: `python -m pytest -v`. Completar "Obtenido" con la ejecución real.
| Caso | Entrada o acción | Esperado | Obtenido |
|--|--|--|--|
|CP01|Registrar y leer users|Hash scrypt| |
|CP02|Usuario `<x>`, clave corta|No se crea| |
|CP03|`ana' OR '1'='1' --`|No ingresa| |
|CP04|Beto edita o borra tarea de Ana|404| |
|CP05|POST sin token|400| |
|CP06|5 claves erradas y luego la correcta|Sigue bloqueada| |
|CP07|Ingresar con 2FA activo|Pide código| |
|CP08|Leer tasks en SQLite|Texto cifrado| |
|CP09|Inspeccionar respuesta|Cabeceras y cookie| |
|CP10|Registrar e ingresar|Eventos auditados| |
|CP11|Reusar enlace de recuperación|400| |
|CP12|21 intentos en un minuto|429| |

## 8. Laboratorio de hacking ético (solo equipos propios)
1. Red: `nmap -sV -p- 127.0.0.1`. Revisar puertos inesperados. Capturar tráfico con Wireshark en loopback y verificar que viaja sobre TLS.
2. Web: OWASP ZAP, escaneo automático a https://127.0.0.1:5000 y luego exploración autenticada.
3. Sistema operativo: `netstat -ano` o `ss -tlnp`; usuario que ejecuta la app; permisos de instance/ (en Windows, `icacls instance`).
4. Base de datos: abrir database.db con DB Browser for SQLite; comprobar hashes y cifrado; probar qué pasa si alguien copia también data.key.
5. Dependencias: `pip install pip-audit` y `pip-audit -r requirements.txt`.

| Hallazgo | Componente | Evidencia | Riesgo | Corrección | Repetición |
|--|--|--|--|--|--|
| | | | | | |

## 9. Limitaciones
Servidor de desarrollo; el límite por IP vive en memoria y no detiene un DoS distribuido; el bloqueo permite bloquear a terceros; cambiar la clave o salir no revoca cookies copiadas; el registro puede revelar usuarios; las claves están junto a los datos; el enlace de recuperación aparece en la consola.

## 10. Plan y reparto
| Persona | Día 1 | Día 2 |
|--|--|--|
|1|Instalar, pytest, correcciones|Demo|
|2|Interfaz y pruebas manuales|Diapositivas|
|3|Laboratorio de red y sistema|Hallazgos|
|4|Informe|Evidencias y ensayo|

Demo (5 min): registro y 2FA; tarea y base cifrada; acceso ajeno; bloqueo; recuperación; auditoría.
