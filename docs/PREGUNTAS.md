# SecureTask · Preguntas frecuentes y defensa académica

Este documento contiene una selección de preguntas probables que el docente podría plantear durante la exposición, junto con respuestas técnicas breves y defensas basadas en los requisitos no funcionales (RNF).

---

## 1. Criptografía y contraseñas

**Q: ¿Por qué eligieron scrypt en lugar de SHA-256 o bcrypt para las contraseñas?**
**A:** SHA-256 es una función de hash rápida diseñada para integridad de datos, lo que la hace vulnerable a ataques de fuerza bruta por hardware especializado (GPU/ASIC). scrypt (usado vía Werkzeug) es una función de derivación de claves "memory-hard": exige una cantidad significativa de memoria, lo que encarece y ralentiza enormemente los intentos de craqueo masivo en paralelo.

**Q: Si un atacante roba la base de datos, ¿puede descifrar las tareas de los usuarios?**
**A:** No solo con la base de datos. Los títulos y descripciones están cifrados con Fernet (AES-128-CBC + HMAC-SHA256). Necesitaría también el archivo `instance/data.key`. Por eso documentamos que la seguridad del sistema depende de la protección física y de permisos del directorio `instance/`.

**Q: ¿Cómo evitan que el servidor tarde más tiempo en responder si un usuario no existe? (Enumeración)**
**A:** En el proceso de login, si el nombre de usuario no se encuentra en la base de datos, el servidor ejecuta una comparación contra un hash ficticio (`DUMMY`). Esto iguala el tiempo de procesamiento con el de un usuario existente, evitando que un atacante deduzca qué nombres son válidos midiendo la latencia de respuesta.

---

## 2. Autenticación y sesiones

**Q: ¿Por qué usan sesiones de servidor en lugar de cookies firmadas (JWT o similares)?**
**A:** Las cookies firmadas que guardan todo el estado en el cliente son difíciles de revocar antes de que caduquen. Al usar sesiones de servidor, podemos invalidar una sesión instantáneamente (logout, cambio de clave o revocación remota) simplemente marcándola como revocada en la base de datos. Además, la cookie solo viaja con un identificador (sid) aleatorio, reduciendo la superficie de exposición.

**Q: ¿Qué significa el prefijo `__Host-` en la cookie de sesión?**
**A:** Es una medida de endurecimiento (cookie prefix). Obliga a que la cookie se envíe solo por HTTPS (`Secure`), que el `Path` sea `/` y, lo más importante, impide que se defina un dominio (`Domain`). Esto protege contra ataques de fijación de cookies desde subdominios menos seguros.

**Q: ¿Cómo protegen el secreto TOTP de un usuario?**
**A:** El secreto no se guarda en texto claro en la base de datos; se guarda cifrado con la clave maestra de la aplicación (`data.key`). Solo se descifra en memoria el tiempo estrictamente necesario para validar el código ingresado.

---

## 3. Ataques y mitigaciones

**Q: ¿Cómo previene su aplicación el secuestro de clics (Clickjacking)?**
**A:** Implementamos la cabecera `X-Frame-Options: DENY` y la directiva `frame-ancestors 'none'` en la CSP. Esto impide que la aplicación sea cargada dentro de un `<iframe>` en un sitio malicioso.

**Q: El CAPTCHA que implementaron es muy sencillo (aritmético). ¿Es suficiente?**
**A:** En el contexto de este laboratorio, sí. Actúa como una barrera de coste que se activa solo tras 3 fallos desde una misma IP. No pretende detener a un adversario con recursos de IA, sino dificultar los scripts automatizados básicos sin depender de servicios externos como reCAPTCHA, lo cual es coherente con nuestro requisito de no usar CDNs ni scripts de terceros.

**Q: ¿Qué pasa si un usuario intenta subir una tarea de 10 MB?**
**A:** Tenemos un límite de 20 POST sensibles por minuto por IP para evitar abusos. Además, Flask y Werkzeug tienen límites de tamaño de petición por defecto. En producción, esto se reforzaría en el proxy inverso (Nginx/Gunicorn) para proteger la disponibilidad.

---

## 4. Arquitectura y laboratorio

**Q: ¿Por qué dicen que la búsqueda de tareas se hace "en memoria"?**
**A:** Como el título y el cuerpo están cifrados en la base de datos, el motor SQL no puede buscar texto dentro de ellos. La aplicación descarga las tareas del usuario, las descifra en el servidor y luego filtra los resultados. Es un compromiso necesario para mantener la privacidad de los datos en reposo sin usar extensiones de búsqueda cifrada compleja.

**Q: ¿Qué hallazgo destacable obtuvieron en el laboratorio?**
**A:** Detectamos que en sistemas de archivos NTFS (como los de Windows a través de WSL), los permisos de Linux (`chmod 600`) no se aplican realmente y el archivo aparece como accesible para todos (`777`). Lo documentamos como un hallazgo crítico para el despliegue: en un servidor real se debe usar un sistema de archivos POSIX (ext4) para que la protección de las claves sea efectiva.

**Q: ¿Es el contenedor Docker apto para producción?**
**A:** No tal como está. Es una prueba de concepto que usa el servidor de desarrollo de Flask y un certificado TLS autofirmado. Para producción, el contenedor debería usar un servidor WSGI como Gunicorn y el TLS debería ser gestionado por un proxy inverso con certificados válidos (como Let's Encrypt).
