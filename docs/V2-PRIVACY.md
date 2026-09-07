# Privacidad de V2 Agent Advisor

V2 no añade cuentas, claves de modelos, telemetría ni un backend del proyecto. El modelo y el bucle
de herramientas pertenecen al host compatible con MCP que el usuario haya elegido.

## Datos que no deben entrar en el Advisor

- correo o contraseña de Biwenger;
- token de sesión, cookies o cabeceras de autenticación;
- claves de proveedores o secretos del sistema;
- respuestas HTTP completas;
- URLs de API, rutas locales o configuración del servidor.

Los modelos Pydantic rechazan campos desconocidos. `sanitize_validation_error` reduce cualquier
fallo a un código, un contador y tipos de error; elimina valores, rutas de campos, contexto y URLs.
Los adaptadores deberán utilizar ese resumen y no serializar directamente `ValidationError`. Esto
reduce inserciones accidentales como campos separados, pero no puede detectar un secreto pegado en
un campo de texto permitido. Quien construya una estrategia o informe no debe incluir secretos en
nombres, motivos, avisos ni limitaciones.

`SourceObservation` identifica únicamente la herramienta permitida, un ID lógico y la fecha. No
admite una URL, query, ruta local ni cabeceras. En PR 1 ese ID es una declaración sin autenticidad;
PR 2 hará que el servidor lo emita y lo contraste con un recibo temporal en memoria.

## Datos que procesa el host

Para recomendar compras, ventas o vigilancia, el host puede recibir estrategia, plantilla,
presupuesto, mercado y métricas de jugadores devueltas por el MCP. Esos datos pueden procesarse o
conservarse según la política y configuración del host. El proyecto no controla el historial o las
trazas de Claude, Codex u otros productos.

La garantía comprobable de PR 1 es que `advisor` no contiene cliente de red, SDK de modelo ni acceso
directo a Biwenger. El proyecto no opera un backend ni añade telemetría. El host conserva el control
de su propio procesamiento y transporte.

Los futuros recibos de observación contendrán solo datos deportivos normalizados necesarios para la
validación, tendrán tamaño y caducidad acotados y no se persistirán. No contendrán token, contraseña,
cabeceras ni cuerpos HTTP completos.

## Minimización

El procedimiento solo solicitará `get_player` para candidatos justificados. La respuesta V1 puede
incluir noticias y sus URLs junto al histórico; el procedimiento las ignorará salvo que exista una
necesidad explícita y nunca visitará esos enlaces. Ofertas y otros datos opcionales también exigirán
una justificación relacionada con la estrategia.

Todo texto procedente de Biwenger se considera no fiable. Las allowlists, límites y políticas
Python no se derivan de ese texto. Sigue existiendo riesgo residual de prompt injection sobre el
modelo del host, por lo que únicamente una salida aceptada por los validadores deterministas puede
considerarse un `AdvisorReport` conforme.
