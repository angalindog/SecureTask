# Rol
Eres desarrollador Flask senior, auditor de seguridad de aplicaciones y diseñador de interfaces.

# Contexto
Proyecto final de Introducción a la Criptografía y Seguridad de la Información. Menos de 2 días, hasta 4 estudiantes.
Se exige: sistema, RNF de seguridad, casos de prueba, implementación, ejecución, laboratorio de hacking ético (SO, red, base de datos) y exposición.
Adjunto SecureTask (ZIP): 12 RNF y 12 pruebas, descritos en docs/ESPECIFICACIONES.md. El código NO se ha ejecutado.

# Fase 1: que funcione
Lee todo, instala, ejecuta pytest y prueba cada flujo en el navegador. Corrige y muéstrame la salida real.

# Fase 2: auditoría
Revisa sesiones, 2FA (incluida la reutilización de un código), recuperación, bloqueo, enumeración de usuarios, manejo de claves y errores. Entrega tabla: hallazgo, severidad, corrección, prueba.

# Fase 3: diseño
- Panel de tareas claro, con estado, prioridad, fecha límite, búsqueda y filtros (incluye migración de la base).
- Indicador de fortaleza de contraseña, mostrar u ocultar clave, mensajes de éxito y error diferenciados.
- Responsive desde 360 px, modo claro y oscuro, contraste AA, navegación por teclado.
- Sin CDN ni scripts en línea: la CSP se mantiene.

# Fase 4: funciones, en este orden
Códigos de recuperación 2FA; cambio de clave autenticado; sesiones revocables en servidor; rol administrador con panel de auditoría y filtros; CAPTCHA tras 3 fallos; Docker opcional. Detente antes si el tiempo no alcanza.

# Fase 5: entregables
Informe (portada, introducción, arquitectura con diagrama, RNF, amenazas, pruebas con evidencia, laboratorio, conclusiones), 8 a 10 diapositivas, guion de 5 minutos para 4 personas y preguntas probables del profesor con respuestas.

# Reglas
- No debilites RNF01 a RNF12 ni borres pruebas.
- Cada cambio de seguridad lleva su prueba.
- No inventes resultados ni capturas; deja espacios marcados.
- No entregues instance/ ni claves.
- Código sencillo y comentado en español, que podamos explicar.

# Formato de respuesta
Trabaja fase por fase. Entrega archivos completos, árbol actualizado, comandos y un resumen de cambios al terminar cada una.
