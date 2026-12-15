# Preguntas probables del profesor

Respuestas cortas para preparar la ronda de preguntas. Están agrupadas por tema; quien expuso cada
parte debería responder las de su tema.

## Criptografía

**¿Por qué scrypt y no SHA-256 para las contraseñas?**
SHA-256 es muy rápido, y eso es malo para contraseñas: con la base robada, una GPU prueba miles de
millones por segundo. scrypt es lento a propósito y además necesita memoria (32 MiB por intento con
nuestros parámetros), lo que encarece los ataques en paralelo con GPU o hardware dedicado. La sal
aleatoria evita las tablas precalculadas.

**¿Por qué Fernet y no AES directamente?**
Fernet es AES-128 en modo CBC con IV aleatorio más HMAC-SHA256 sobre el resultado. Usarlo evita los
errores comunes al programar AES a mano: repetir el IV, usar ECB u olvidar la autenticación. AES-GCM
también habría servido, pero obliga a manejar bien los nonces; Fernet ya trae todo resuelto.

**¿Qué significa que los títulos empiecen por `gAAAAA`?**
Es el comienzo de cada token de Fernet en Base64: el byte de versión `0x80` seguido de la fecha, cuyos
primeros bytes son ceros. No es parte del texto cifrado.

**Si se roban la base de datos, ¿pueden leer las tareas?**
Solo con la base, no: ven hashes scrypt y textos cifrados. Si además se roban `data.key`, sí; lo
probamos en el laboratorio (hallazgo H6). Por eso la clave tiene permisos 0600 y no se entrega, y en
producción habría que guardarla fuera del servidor, en un gestor de secretos.

**¿Por qué la sesión y el enlace de recuperación se firman y no se cifran?**
Porque lo que necesitamos ahí es integridad: que el usuario no pueda cambiar su contenido. El HMAC lo
garantiza. No guardamos nada secreto en la cookie; el secreto TOTP pendiente, que es la excepción,
va cifrado con Fernet.

**TOTP usa HMAC-SHA1. ¿No está roto SHA-1?**
Lo que se rompió de SHA-1 es la resistencia a colisiones. HMAC no depende de esa propiedad, así que
HMAC-SHA1 sigue siendo seguro. Además es lo que usan por defecto las aplicaciones de autenticación.

**¿Cómo evitan que un código TOTP se reutilice?**
Guardamos el último paso de tiempo aceptado (`totp_last`). Un código de ese paso o de uno anterior se
rechaza, aunque todavía esté dentro de la ventana de 30 segundos.

**¿Por qué el identificador de sesión se guarda con SHA-256 sin sal?**
Porque es un valor aleatorio de 256 bits: no hay diccionario posible y la sal no aporta nada. La sal
hace falta cuando el valor original es predecible, como una contraseña.

**¿Y los códigos de recuperación?**
Son de 40 bits para que se puedan escribir a mano. Con la base robada se podrían encontrar por fuerza
bruta, aunque al atacante le seguiría faltando la contraseña. Está en las mejoras: calcularlos con
un HMAC con clave.

**¿Qué es X25519MLKEM768?**
Es el acuerdo de llaves que negoció TLS 1.3 en la captura. Combina Diffie-Hellman sobre la curva
X25519 con ML-KEM-768, un algoritmo poscuántico estandarizado por el NIST (FIPS 203). Si alguien graba
el tráfico hoy, no podría descifrarlo más adelante con un computador cuántico. Lo trae OpenSSL 3.5 por
defecto; no lo configuramos nosotros.

**El certificado es autofirmado. ¿Entonces TLS no sirve?**
Sí cifra, pero no autentica al servidor: el navegador no puede saber si habla con nosotros o con un
intermediario. Es el problema del ataque de intermediario sobre Diffie-Hellman. En producción hace
falta un certificado de una autoridad de certificación.

## Autenticación y sesiones

**¿Cómo evitan que se sepa qué usuarios existen?**
El mensaje de error es el mismo para usuario inexistente y contraseña equivocada, y si el usuario no
existe igual se calcula scrypt contra un hash de relleno, para que el tiempo de respuesta no lo delate.
El registro tampoco confirma si un nombre ya estaba tomado.

**¿Por qué sesiones de servidor y no solo una cookie firmada?**
Una cookie firmada no se puede invalidar antes de que venza. Con sesiones en el servidor podemos
revocarlas al salir, al cambiar la contraseña o desde "Mi cuenta".

**¿Qué hace el prefijo `__Host-` de la cookie?**
Obliga a que la cookie tenga `Secure`, `Path=/` y no tenga `Domain`. Así un subdominio no puede
sobrescribirla.

## Ataques y laboratorio

**¿Qué pasa si alguien envía una tarea de 10 MB?**
La aplicación limita el cuerpo de las peticiones a 16 KB (`MAX_CONTENT_LENGTH`) y responde 413 con una
página de error genérica. En producción también se limitaría en el proxy (Nginx, por ejemplo).

**El CAPTCHA lo resolvió un script. ¿Para qué sirve entonces?**
Frena a alguien que intente a mano o con herramientas genéricas, pero no a un script hecho para la
aplicación; lo encontramos en el laboratorio (H5). La fuerza bruta la detienen el bloqueo de la cuenta
tras cinco fallos y el límite de 20 POST por minuto. Un CAPTCHA más fuerte exigiría un servicio externo
o imágenes, y eso rompe la política de contenido que tenemos.

**¿El bloqueo de cuenta no permite bloquear a otro usuario a propósito?**
Sí, es una limitación conocida: cinco intentos fallidos bloquean la cuenta de cualquiera durante 15
minutos. El límite por IP lo reduce, pero no lo evita si el atacante usa muchas IP.

**¿Cómo protegen contra clickjacking?**
Con `X-Frame-Options: DENY` y `frame-ancestors 'none'` en la CSP: la aplicación no se puede cargar
dentro de un `iframe`.

**¿Qué encontraron con ZAP?**
Ninguna falla de riesgo alto ni medio. Cuatro alertas bajas: la versión del servidor en la cabecera
`Server` y tres cabeceras de aislamiento que faltaban (COOP, COEP y CORP). Las corregimos y el segundo
escaneo ya no las reporta.

**¿Por qué el proceso no debía poder escribir en su código?**
Si alguien lograra ejecutar código dentro de la aplicación, podría modificar `app.py` y dejar una puerta
trasera que sobreviva a reinicios. Ahora el código es de root y el usuario de la aplicación solo puede
escribir en `instance/`.

**¿Docker sirve para producción así como está?**
No. Usa el servidor de desarrollo de Flask y un certificado autofirmado. En producción iría un
servidor WSGI como Gunicorn detrás de un proxy inverso como Nginx, con un certificado válido.
