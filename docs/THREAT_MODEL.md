# Modelo de amenazas

## Alcance y activos

Los activos protegidos son la contraseña de Biwenger, el token de sesión, los identificadores internos de cuenta y liga, y las respuestas privadas de la liga. El sistema operativo y el proceso MCP local forman parte del entorno de confianza del usuario. Biwenger es el servicio externo necesario. El host compatible con MCP y cualquier servicio de inferencia que utilice forman otro límite elegido por el usuario.

## Límites de confianza

- El MCP recibe parámetros deportivos, pero ninguna herramienta acepta credenciales.
- La contraseña cruza únicamente del navegador local al proceso MCP por loopback y de este a `https://biwenger.as.com/api/v2/auth/login`.
- El token cruza del proceso al llavero y a los endpoints privados permitidos de Biwenger.
- Las respuestas deportivas cruzan del MCP al host y pueden salir del ordenador hacia el servicio de inferencia configurado por ese host.
- Nombres, noticias y cualquier texto de la API son datos no fiables. Las allowlists y políticas locales no se derivan de ellos, aunque queda riesgo residual de que intenten influir en el modelo del host.

## Amenazas y controles

| Amenaza | Control |
|---|---|
| Otro sitio intenta enviar el formulario local | `Origin`, `Host`, dirección loopback y nonce aleatorio obligatorios; CSP, `frame-ancestors 'none'` y caducidad de diez minutos. |
| Un recurso visual externo rastrea o altera el asistente | HTML, CSS y JavaScript autocontenidos; CSP con `default-src 'none'`; no se cargan fuentes, imágenes ni scripts remotos. |
| Acceso desde la red local | El socket escucha exclusivamente en `127.0.0.1` y rechaza clientes o hosts distintos. |
| Fuerza bruta o cuerpos enormes | Un solo asistente activo, caducidad y límite de 16 KiB; Biwenger conserva sus propios límites de acceso. |
| Filtración en argumentos, logs o errores | No existen argumentos MCP de credenciales, no se registran cuerpos y los errores son mensajes cerrados. |
| Robo del paquete | El paquete no contiene configuración local; se construye desde una lista cerrada y se inspecciona antes de firmarse. |
| Peticiones deportivas de escritura | El transporte deportivo solo permite `GET` contra rutas exactas. El único `POST` externo es el inicio de sesión. |
| Redirección o proxy hostil | `follow_redirects=False`, `trust_env=False`, TLS y hosts constantes. |
| Respuesta manipulada o cambio de API | Modelos estrictos en campos críticos, límites de tamaño y comprobaciones de liga, usuario, competición y puntuación. |
| Llavero no disponible | La conexión falla de forma cerrada; el token no cae a un archivo en texto claro. |
| El host conserva o transmite datos deportivos | La documentación separa ese límite; el proyecto no opera un backend, no añade telemetría y mantiene credenciales fuera de resultados y contratos Advisor. El usuario controla la elección y configuración del host. |
| Texto de Biwenger intenta alterar una recomendación | Se marca como no fiable; las herramientas permitidas y las políticas deterministas se definen en Python. Solo un informe aceptado por el validador puede declarar conformidad V2. |
| El host inventa una fuente o altera un valor observado | PR 1 solo valida coherencia interna. PR 2 emitirá IDs opacos y recibos temporales desde el mismo MCP; PR 3 comparará contra ellos los campos usados por las políticas. |

## Riesgos residuales

Un proceso con acceso a la sesión del usuario de macOS o al proceso MCP puede acceder a datos que el usuario ya puede consultar. El token tiene los permisos de la sesión original, aunque este código solo exponga lecturas. Biwenger no ofrece aquí una API OAuth pública documentada con permisos limitados. La API privada puede cambiar o dejar de admitir estas llamadas.

El proyecto no puede imponer la política de retención del host ni impedir que una respuesta libre del modelo omita el validador Advisor. El texto no fiable puede afectar a la redacción del modelo. Las validaciones deterministas reducen sus efectos sobre un `AdvisorReport` conforme, pero no convierten todo el comportamiento del host en un límite controlado por este repositorio.

La copia autocreada `-dev-signed.mcpb` confirma criptográficamente el proceso de construcción, pero no aporta la identidad de una autoridad pública y Claude Desktop no puede previsualizar actualmente ese formato anexo. El paquete instalable es un ZIP estricto y su integridad se publica mediante SHA-256. Una distribución estable deberá revisar de nuevo el formato de firma y usar una identidad adecuada.
