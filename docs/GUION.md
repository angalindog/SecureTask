# Guion de la exposición

Diez minutos, 12 diapositivas (`docs/PRESENTACION.pptx`; el mismo contenido en `docs/PRESENTACION.pdf`). Las diapositivas tienen pocas palabras: lo que explica cada una está aquí y también en las notas del orador. Es una base para ensayar, no para leer; cada uno lo dice con sus palabras.

| Quién | Diapositivas | Tiempo |
|--|--|--|
| Andrés | 1 a 4, 11 y 12 | unos 3 minutos |
| John | 5 a 7 | unos 3 minutos |
| Camilo | 8 a 10 | unos 3 minutos |

---

## Andrés

**Diapositiva 1. Apertura**

(Diapositiva de apertura: se deja mientras el profesor indica que podemos empezar.)

**Diapositiva 2. Portada**

Buenos días, profesor. Somos Andrés, John y Camilo. Les vamos a presentar SecureTask, nuestro proyecto final: una aplicación web pequeña en la que implementamos requisitos de seguridad, los probamos y después la atacamos nosotros mismos para ver qué se nos había escapado.

**Diapositiva 3. ¿Qué hicimos?**

Hicimos tres cosas. Primero, la aplicación: un gestor de tareas personales en Flask. La escogimos porque, aunque parece inofensiva, tiene lo que hay que proteger en casi cualquier aplicación web: cuentas con contraseña, datos personales, sesiones y una forma de recuperar el acceso. Segundo, le implementamos seis requisitos de seguridad, cada uno con al menos una prueba automatizada; en total son 36 pruebas y pasan todas. Y tercero, montamos un laboratorio de hacking ético contra nuestro propio sistema para encontrar lo que las pruebas no veían.

**Diapositiva 4. Arquitectura**

Así está organizada. El navegador solo habla con el servidor por HTTPS. Antes de llegar a las rutas, cada petición pasa por tres filtros: el límite de peticiones por IP, el token CSRF y la verificación de la sesión. Las rutas usan una capa criptográfica para cifrar, calcular hashes y firmar, y guardan los datos en SQLite. Las claves y la base viven en la carpeta instance, con permisos que solo dejan leer al usuario de la aplicación, y esa carpeta nunca se entrega. Las líneas punteadas son las dos fronteras de confianza: entre el navegador y el servidor, y entre la aplicación y el disco. John les cuenta los requisitos y la criptografía.

---

## John

**Diapositiva 5. Los 6 requisitos**

Estos son los seis requisitos. Cada uno agrupa controles que protegen lo mismo, y los relacionamos con las categorías del OWASP Top 10 de 2025. El primero es que los datos estén protegidos con criptografía, que explico en las dos diapositivas siguientes. Después, que las entradas no permitan inyección; que cada usuario solo vea sus tareas, de modo que si Beto intenta abrir una de Ana el servidor responde 404, y que ningún formulario se pueda enviar desde otro sitio gracias al token CSRF; una autenticación fuerte, con bloqueo tras cinco fallos, límite de peticiones y segundo factor; la conexión por HTTPS con sesiones de quince minutos; y por último la recuperación de contraseña con un enlace que vence y un registro de auditoría. Cada requisito tiene sus casos de prueba, doce en total, y escribimos 24 pruebas más para los controles que agregamos. Son 36 y pasan todas.

**Diapositiva 6. Lo que se guarda**

Ahora la criptografía. Lo primero es cómo se guardan los datos. Las contraseñas no se guardan: se guarda su hash con scrypt. A diferencia de SHA-256, scrypt es lento a propósito y además gasta memoria; con nuestros parámetros, cada intento de un atacante necesita 32 megas, así que probar millones de contraseñas con una GPU se vuelve muy caro. Cada usuario tiene su propia sal. Las tareas, en cambio, hay que poder leerlas después, entonces se cifran con Fernet, que combina dos cosas que vimos en clase: AES en modo CBC con un vector de inicialización aleatorio, para que no se puedan leer, y un HMAC-SHA256 sobre el resultado, para que nadie las altere sin que lo notemos. Si uno abre la base, los títulos solo se ven como textos que empiezan por gAAAAA.

**Diapositiva 7. Lo que se firma y lo que viaja**

Lo segundo es lo que se firma y lo que viaja. La cookie de sesión y el enlace para recuperar la contraseña no se cifran, se firman con HMAC: el usuario puede leerlos, pero si cambia algo la firma deja de coincidir. El segundo factor es TOTP: el celular y el servidor calculan un HMAC de la hora en pasos de 30 segundos, y guardamos el último paso usado para que un código no sirva dos veces. Y la conexión va por TLS 1.3; en la captura vimos que se negoció un acuerdo de llaves híbrido, X25519 con ML-KEM, pensado para resistir computadores cuánticos. El punto débil es el certificado: como es autofirmado, cifra pero no prueba con quién estamos hablando, que es justo el ataque de intermediario sobre Diffie-Hellman que vimos en clase. Camilo les cuenta el laboratorio.

---

## Camilo

**Diapositiva 8. Laboratorio: la red**

Para el laboratorio montamos una red de Docker aislada con tres contenedores: la aplicación, un equipo atacante con nmap y Wireshark, y OWASP ZAP. Todo contra nuestro propio sistema. El escaneo de nmap encontró un solo puerto abierto, el 5000, pero el servidor anunciaba exactamente qué software y qué versión usaba, y eso le ahorra trabajo a un atacante; fue nuestro primer hallazgo. Después capturamos el tráfico mientras un usuario ingresaba: todo va cifrado con TLS 1.3. Buscamos la contraseña en los bytes capturados y no aparece ni una vez.

**Diapositiva 9. Laboratorio: la aplicación**

Contra la aplicación probamos los ataques típicos: inyección SQL en el ingreso, un formulario sin token CSRF, abrir tareas de otro usuario, meter un script en el título de una tarea y entrar al panel de administración sin permiso. Ninguno funcionó, y ZAP no encontró fallas de riesgo alto ni medio. Lo más interesante fue la fuerza bruta. Al cuarto intento la aplicación pide un CAPTCHA, pero la pregunta es una suma escrita en el HTML, y nuestro script la resolvió solo. O sea, el CAPTCHA no sirvió. Lo que sí detuvo el ataque fue el bloqueo de la cuenta: cuando el script llegó a la contraseña correcta, la cuenta ya estaba bloqueada.

**Diapositiva 10. Hallazgos y correcciones**

En total encontramos seis cosas. Corregimos cuatro: quitamos la versión del servidor, añadimos tres cabeceras que pedía ZAP, hicimos que la aplicación no pueda modificar su propio código y actualizamos un pip vulnerable que venía en la imagen; después volvimos a escanear para comprobar que ya no aparecían. Las otras dos las dejamos documentadas: el CAPTCHA, porque el bloqueo ya cubre ese riesgo, y la clave de cifrado: si alguien se roba la base y además data.key, puede leer las tareas. Eso lo probamos: sin la clave solo se ven hashes y textos cifrados; con ella, todo. Andrés cierra.

---

## Andrés

**Diapositiva 11. Conclusiones**

Para cerrar: los seis requisitos funcionan y las 36 pruebas pasan. Lo que más aprendimos es que no hizo falta programar ningún algoritmo a mano; lo difícil fue escoger el adecuado para cada dato: hash lento para las contraseñas, cifrado para lo que hay que leer después y firma para lo que solo hay que proteger de cambios. Y el laboratorio nos mostró fallas que estaban en la configuración y no en el código. Lo que queda por mejorar es usar un certificado de una autoridad, sacar la clave de cifrado del servidor y proteger mejor los códigos de recuperación.

**Diapositiva 12. Gracias**

Muchas gracias. Quedamos atentos a sus preguntas.

---

## Para el ensayo

- Cronometrar cada parte al menos dos veces; cada uno debería quedar cerca de 3 minutos.
- Si alguien se pasa, recortar ejemplos, no el cierre.
- Tener la aplicación abierta por si el profesor pide verla funcionando.
- No mostrar la carpeta `instance/` ni contraseñas reales.
- Las preguntas probables y sus respuestas están en `PREGUNTAS.md`.
