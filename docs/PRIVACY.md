# Política de privacidad de Biwenger MCP

Última actualización: 7 de septiembre de 2026.

Biwenger MCP es un proyecto local, de código abierto y no oficial. No opera un backend propio, no
incluye telemetría y no recibe centralmente los datos de sus usuarios. La extensión se comunica
directamente desde el ordenador con `biwenger.as.com` y `cf.biwenger.com` para realizar las
consultas solicitadas.

## Autenticación y almacenamiento local

El asistente de conexión recibe temporalmente el correo y la contraseña propia de Biwenger. La
contraseña se usa una sola vez contra `/api/v2/auth/login`, no se escribe en disco y se descarta
después de esa petición. Nunca debe introducirse una contraseña de Google, Apple o Facebook. El
token resultante se guarda en el almacenamiento seguro del sistema; en macOS utiliza el servicio
de Llavero `com.gentlemarc.biwenger-mcp`.

La interfaz está incluida por completo en la extensión. No descarga imágenes, fuentes, hojas de
estilo ni scripts remotos. Su único enlace externo conduce, por decisión del usuario, a la ayuda
oficial para cuentas de Biwenger.

El archivo `~/Library/Application Support/Biwenger MCP/settings.json` contiene únicamente el ID
interno de la liga, el ID de usuario dentro de ella, la competición, la puntuación, la versión de
cliente y preferencias técnicas. No contiene correo, contraseña ni token. La herramienta
`disconnect_biwenger` elimina el elemento del llavero y ese archivo tras una confirmación local.

El archivo de sesión antiguo `.local/session.json` solo se utiliza cuando una ejecución lo indica
explícitamente mediante `--config`. El asistente nuevo no lo migra, modifica ni elimina.

## Datos deportivos y host MCP

Las respuestas pueden contener plantilla, alineación, saldo, puja máxima, mercado, ofertas,
información pública de jugadores y nombres visibles de otros participantes cuando Biwenger los
incluya. El proceso MCP solo los mantiene en memoria y en una caché breve; no guarda respuestas
deportivas ni cuerpos HTTP en registros.

Los resultados se entregan al host compatible que inició la consulta. El host puede enviarlos a un
servicio de inferencia y conservar conversación o trazas según su producto, configuración y
condiciones. El proyecto no controla ese tratamiento ni opera un backend intermedio. La política
aplicable a ese procesamiento es la del host elegido por el usuario.

## V2 Agent Advisor

V2 no añade cuentas, claves de modelos, telemetría ni un backend. El modelo y el bucle de
herramientas pertenecen al host compatible con MCP.

Los siguientes datos no deben entrar en una estrategia, evidencia o informe Advisor:

- correo o contraseña de Biwenger;
- token de sesión, cookies o cabeceras de autenticación;
- claves de proveedores o secretos del sistema;
- respuestas HTTP completas;
- URLs de API, rutas locales o configuración del servidor.

Los modelos Pydantic rechazan campos desconocidos. `sanitize_validation_error` reduce cualquier
fallo a un código, un contador y tipos de error; elimina valores, rutas de campos, contexto y URLs.
Los adaptadores deberán utilizar ese resumen y no serializar directamente `ValidationError`.

Esta protección no puede detectar un secreto pegado dentro de un campo de texto permitido. Los
nombres de estrategia, motivos, riesgos, avisos y limitaciones tampoco deben contener secretos.

`SourceObservation` contiene únicamente una herramienta permitida, un ID lógico y una fecha. En
PR 1 ese ID solo demuestra coherencia interna. PR 2 hará que el servidor lo emita y lo contraste
con un recibo temporal en memoria. Esos recibos contendrán únicamente datos deportivos
normalizados necesarios para validar, tendrán tamaño y caducidad acotados y no se persistirán. No
contendrán tokens, contraseñas, cabeceras ni cuerpos HTTP completos.

La biblioteca `advisor` de PR 1 no contiene cliente de red, SDK de modelos ni acceso directo a
Biwenger.

### Minimización y texto no fiable

El procedimiento solo solicitará `get_player` para candidatos justificados. La respuesta V1 puede
incluir noticias y sus URLs junto al histórico; el procedimiento las ignorará salvo que exista una
necesidad explícita y nunca visitará esos enlaces. Las ofertas y otros datos opcionales también
exigirán una justificación relacionada con la estrategia.

Todo texto procedente de Biwenger se considera no fiable. Las allowlists, límites y políticas
Python no se derivan de ese texto. Sigue existiendo riesgo residual de prompt injection sobre el
modelo del host. Solo una salida aceptada por los validadores deterministas puede considerarse un
`AdvisorReport` conforme.

## Servicios de terceros

El uso de Biwenger y el tratamiento que ese servicio hace de la cuenta se rigen por sus propios
términos y ajustes de privacidad. Antes de publicar o distribuir la extensión debe revisarse que
su uso sea compatible con las condiciones vigentes de Biwenger. El usuario también debe revisar
las condiciones y controles de privacidad del host MCP que elija.
