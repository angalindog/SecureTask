# SecureTask · Guion de exposición (5 minutos, 3 personas)

**Regla de oro:** el guion se ensaya, no se lee. Las frases siguientes son una base para
decir con palabras propias. Cada bloque tiene un tiempo objetivo y una diapositiva de
entrada. Si el equipo se retrasa, se recortan los ejemplos, nunca la conclusión.

**Reparto**

| Persona | Bloques | Diapositivas | Tiempo |
|--|--|--|--|
| Persona 1 | Problema, arquitectura y RNF; cierre | 1–4 y 10 | 0:00–1:40 y 4:40–5:00 |
| Persona 2 | Producto, interfaz e identidad | 5–6 | 1:40–3:00 |
| Persona 3 | Administración, evidencias y laboratorio | 7–9 | 3:00–4:40 |

**Antes de empezar**

- Proyector en 16:9; comprobar que se ve la diapositiva 1.
- Cerrar notificaciones y cualquier pestaña con datos reales.
- No mostrar `instance/`, claves, códigos de recuperación ni contraseñas.
- Si se hace demo en vivo, tener el servidor ya levantado y un usuario de laboratorio;
  la demo no forma parte de los 5 minutos.

---

## Persona 1 · Apertura, problema y arquitectura (0:00–1:40)

### 0:00 · Diapositiva 1 · Portada

> Buenos días. Somos **[Nombre 1]**, **[Nombre 2]** y **[Nombre 3]**. Presentamos
> **SecureTask**, un gestor de tareas personales que usamos como laboratorio para aplicar
> y demostrar seguridad. No venimos a decir que sea perfecto: mostraremos qué protegimos,
> cómo lo probamos y qué límites quedan.

*Pausa breve. Mirar al público, no a la pantalla.*

### 0:18 · Diapositiva 2 · Una tarea también es un sistema de confianza

> Una lista de tareas parece inofensiva, pero concentra credenciales, datos personales,
> sesiones y recuperación de acceso. Una implementación ingenua comete errores clásicos:
> contraseñas en texto claro, SQL concatenado, formularios sin CSRF, sesiones que nunca
> caducan o mensajes que revelan si un usuario existe.
>
> Por eso adoptamos una regla: **ningún control de seguridad se considera terminado sin una
> prueba o una evidencia reproducible**. Y lo que no pudimos ejecutar, lo declaramos como
> no ejecutado.

### 0:58 · Diapositiva 3 · Arquitectura

> La arquitectura tiene cuatro capas. El **cliente** usa HTML semántico, CSS y JavaScript
> propios: sin CDN, sin código en línea y con una CSP que solo permite el propio origen.
> **Flask** aplica CSRF, cabeceras, límite de peticiones y validación de sesión antes de
> llegar a las rutas. **SQLite** guarda usuarios, tareas, sesiones, códigos y auditoría.
> **instance/** contiene las claves, la base y el log: es privado y no se entrega.
>
> Hay dos fronteras de confianza: navegador-servidor y aplicación-disco. Las claves nunca
> viajan al cliente.

### 1:28 · Diapositiva 4 · 12 RNF

> Los doce requisitos están implementados y trazados a pruebas: scrypt, SQL parametrizado,
> control por propietario, CSRF, bloqueo tras cinco fallos, TOTP, Fernet en reposo, sesión
> de quince minutos, auditoría sin secretos, reset de un solo uso y límite de peticiones.
> La suite termina en **35 de 35**.

*Ceder la palabra a la Persona 2.*

---

## Persona 2 · Producto e identidad (1:40–3:00)

### 1:40 · Diapositiva 5 · Fase 3

> En la fase 3 convertimos la lista en una herramienta útil. Las tareas tienen estado,
> prioridad y fecha límite, con marca de vencida. Se pueden buscar y filtrar, y migramos
> bases antiguas sin perder datos.
>
> La interfaz es responsive de verdad: la probamos a **1280 y 360 píxeles** sin
> desbordamiento. Tiene modo claro y oscuro persistente, navegación por teclado y contraste
> AA medido: el mínimo fue **6.36 a 1**, cuando el umbral es 4.5. Todo sin CDN ni estilos
> en línea, para mantener la CSP estricta.

### 2:20 · Diapositiva 6 · Identidad en capas

> En la fase 4 reforzamos la identidad. El login puede sumar **TOTP**: el secreto se guarda
> cifrado y el último paso usado se registra, así un código no se repite. Si se pierde el
> teléfono hay **diez códigos de recuperación**, hasheados y de un solo uso.
>
> El cambio de contraseña exige la clave actual y revoca las demás sesiones. Las sesiones
> son de servidor: el identificador es aleatorio, en la base solo queda su SHA-256, expira
> a los quince minutos y puede revocarse desde “Mi cuenta”. El cliente nunca decide el rol:
> se lee de la base.

*Ceder la palabra a la Persona 3.*

---

## Persona 3 · Administración, evidencias y laboratorio (3:00–4:40)

### 3:00 · Diapositiva 7 · Administración y abuso

> La administración está separada. El rol se lee de la base y un usuario normal recibe
> **403** en el panel de auditoría. El panel filtra por usuario, evento, IP y fechas con SQL
> parametrizado, y muestra eventos, nunca claves ni códigos.
>
> Contra el abuso hay tres capas: bloqueo de cuenta, **CAPTCHA tras tres fallos por IP** y
> límite de veinte POST sensibles por minuto. El CAPTCHA es aritmético, accesible, y la
> respuesta vive solo en el servidor. Además, la imagen **Docker** se construyó y se
> ejecutó con login real y un usuario sin privilegios.

### 3:35 · Diapositiva 8 · Evidencias

> Estas son las evidencias. **35 pruebas correctas**. En navegador real: 1280 y 360 píxeles
> sin desborde, contraste 6.36, modo oscuro, teclado y cero errores de consola. Probamos
> 2FA, rechazo de replay, recuperación de un solo uso, cambio de clave y CAPTCHA.
>
> En SQLite verificamos hashes scrypt, títulos cifrados con Fernet, sesiones con SHA-256 de
> 64 caracteres e integridad correcta.

### 4:05 · Diapositiva 9 · Laboratorio

> En el laboratorio ejecutamos puertos, TLS, cabeceras, `pip-audit` y Docker. **No
> ejecutamos** nmap, ZAP ni Wireshark: no estaban disponibles y no inventamos resultados.
>
> Encontramos algo que no ocultamos: en NTFS/WSL los permisos POSIX no se reflejan y `stat`
> muestra 777. En un sistema POSIX, la prueba confirma **0600** para las claves y **0700**
> para la carpeta. Para producción haría falta un sistema de archivos adecuado o un gestor
> de secretos.

*Ceder la palabra a la Persona 1 para cerrar.*

---

## Persona 1 · Cierre (4:40–5:00)

### 4:40 · Diapositiva 10 · Conclusiones

> Cerramos con tres ideas. La seguridad es **defensa en capas**: el hash no evita el robo de
> sesión y el CSRF no evita el XSS. **Probar es medir**: treinta y cinco pruebas, navegador
> real, base inspeccionada y contenedor. Y **declarar límites** es parte de la seguridad:
> TLS autofirmado, servidor de desarrollo, estado en memoria y correo simulado.
>
> La seguridad no es una función: es una propiedad del sistema. Gracias. ¿Preguntas?

*Quedarse en la diapositiva 10. Responder una pregunta cada uno, empezando por quien
domine el tema. Si la pregunta es de otro compañero, no interrumpir.*

---

## Tabla de tiempos para ensayo

| Minuto | Diapositiva | Quién | Qué debe quedar claro |
|--|--|--|--|
| 0:00 | 1 | P1 | Saludo y objetivo |
| 0:18 | 2 | P1 | Problema y regla de evidencia |
| 0:58 | 3 | P1 | Cuatro capas y dos fronteras |
| 1:28 | 4 | P1 | 12 RNF y 35/35 |
| 1:40 | 5 | P2 | Producto usable y accesible |
| 2:20 | 6 | P2 | 2FA, recuperación y sesiones |
| 3:00 | 7 | P3 | Admin, abuso y Docker |
| 3:35 | 8 | P3 | Evidencias medibles |
| 4:05 | 9 | P3 | Laboratorio y hallazgo NTFS |
| 4:40 | 10 | P1 | Tres aprendizajes y cierre |

## Ajustes si el tiempo se acorta

- **Si van 20 segundos atrasados:** en la diapositiva 4, decir solo “los doce RNF están
  trazados; la suite termina en 35 de 35”.
- **Si van 40 segundos atrasados:** en la diapositiva 8, omitir la lista de SQLite y decir
  “las evidencias están en docs/evidencias”.
- **Si van 1 minuto atrasados:** saltar la diapositiva 9 y cerrar con la 10; el hallazgo
  NTFS se responde en preguntas.
- **Nunca recortar:** la regla de evidencia, el 35/35, el 2FA y los límites.

## Frases que conviene evitar

- “Es completamente seguro” o “no tiene vulnerabilidades”: no es demostrable.
- “Usamos AES” sin decir que es Fernet (AES + HMAC) y que la clave está en `instance/`.
- “El CAPTCHA impide los bots”: es una barrera disuasoria, no una prueba robusta.
- “Docker es producción”: es una comodidad de demostración con servidor de desarrollo.
- “Lo probamos todo”: mejor “esto es lo que probamos y esto lo que no”.

## Checklist de ensayo

- [ ] Cada persona cronometra su bloque al menos dos veces.
- [ ] Las transiciones se hacen con una frase, sin silencios largos.
- [ ] Nadie lee las diapositivas; se señalan como apoyo.
- [ ] Las cifras se dicen igual que en el informe: 35/35, 6.36:1, 1280/360, 0600/0700.
- [ ] El cierre se dice de memoria y mirando al público.
- [ ] Se ensaya la respuesta a “¿qué no cubre?” sin ponerse a la defensiva.
