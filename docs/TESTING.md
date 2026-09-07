# Pruebas y validación

Este documento separa las pruebas sintéticas reproducibles de las comprobaciones manuales contra
Biwenger. Las respuestas privadas utilizadas en las verificaciones reales no se guardan.

## Suites automáticas

| Componente | Última evidencia local |
|---|---|
| MCP V1 | 110 tests aprobados con Python 3.11 o posterior |
| Advisor PR 1 | 71 tests offline aprobados |
| Ruff | Sin errores en V1 y Advisor |
| CI | Jobs separados para MCP en macOS y Advisor en Ubuntu; su resultado debe comprobarse en GitHub |

Los fixtures son sintéticos y anonimizados. No contienen la cuenta, liga, código de invitación ni
credenciales reales.

### Cobertura del MCP V1

La suite contempla:

- respuestas HTTP 401, 403, 429 y 5xx;
- errores lógicos dentro de HTTP 200, HTML o JSON inválido y timeouts;
- reintentos, caché y coalescencia de consultas;
- IDs de liga o usuario incorrectos, otra puntuación y datos ausentes;
- ofertas vacías o con varios jugadores, fechas del mercado y selección de puntos por `scoreID`;
- login correcto e incorrecto, varias ligas y sistemas de puntuación predefinidos;
- sesión caducada, llavero inaccesible, reconexión y desconexión;
- CSRF, nonce caducado, acceso externo al servidor local y cuerpos excesivos;
- bloqueo de rutas y redirecciones, y ausencia de credenciales en peticiones públicas y errores;
- permisos de configuración, registro dinámico de herramientas y conservación de otras opciones de
  Codex.

La prueba `stdio` utiliza un cliente MCP oficial independiente. También se comprueban
inicialización, descubrimiento, resultados estructurados y errores mediante un cliente en memoria.

### Cobertura de Advisor PR 1

Las pruebas offline cubren:

- estrategia versionada, tipos estrictos, horizonte, riesgo, moneda y jugadores protegidos;
- límites de números, strings y colecciones, incluidos `NaN` e infinitos;
- relación entre recomendaciones, evidencia y observaciones;
- timestamps con zona horaria y fuentes no posteriores al informe;
- semántica mínima de estados completo, parcial e insuficiente;
- protección frente a venta de jugadores protegidos;
- informes con `read_only=true` y `executable=false`;
- sanitización de errores Pydantic sin valores, ubicaciones, contexto o URLs;
- allowlist exclusiva de las nueve herramientas deportivas de lectura;
- ausencia de imports hacia el cliente Biwenger, MCP, HTTP, procesos, LangGraph o SDKs de modelos;
- dependencia de runtime limitada a Pydantic.

## Validación real de capacidades V1

Última comprobación contra Biwenger: **2 de septiembre de 2026**. Solo se ejecutaron consultas
`GET` y no se guardaron sus resultados privados.

| Herramienta | Endpoints | Acceso | Resultado |
|---|---|---|---|
| `get_context` | catalog + home | optional | verified |
| `search_players` | catalog | public | verified |
| `get_player` | catalog + player | public | verified |
| `get_market_evolution` | evolution | public | verified |
| `get_my_team` | catalog + home + user | private | verified |
| `get_budget` | catalog + home + market | private | verified |
| `get_market` | catalog + home + market | private | verified |
| `get_received_offers` | catalog + home + market | private | verified |
| `get_next_round` | catalog + home | private | verified |

`verified` significa que una consulta real y la validación de su contrato tuvieron éxito.
`not_configured` puede describir una ejecución deliberada sin sesión.

El login, el descubrimiento de tres ligas, la selección de la liga activa y las herramientas
privadas se comprobaron mediante el MCPB instalado en Claude Desktop. La liga, fichajes Clásica y
SofaScore coincidieron con la aplicación. Contexto, plantilla, saldo, mercado, ofertas y próxima
jornada se consultaron también mediante un cliente MCP `stdio` independiente; las ofertas vacías
se conservaron como una lista vacía.

## Entrega e instalación

| Comprobación | Resultado registrado |
|---|---|
| Instalación reproducible | `uv sync --frozen` correcto con Python 3.11 o posterior y `uv.lock` |
| Proceso real `stdio` | Nueve herramientas de lectura disponibles; una herramienta de pujas inexistente fue rechazada |
| Registro local de Codex | `codex mcp get biwenger --json` confirmó entrada habilitada, `stdio` y timeout de 60 segundos |
| Manifiesto MCPB 0.4 | Validado con `@anthropic-ai/mcpb` 2.1.2 |
| Contenido del MCPB | 23 archivos de la lista cerrada, sin sesión, token, cachés, pruebas ni claves de firma |
| Firma de desarrollo | Copia separada `-dev-signed.mcpb`; firma PKCS#7 verificada criptográficamente |
| Runtime extraído de MCPB 0.3.0 | `uv --frozen`, handshake y descubrimiento correctos desde un directorio limpio |
| Vista previa de la firma anexa | Claude Desktop rechazó los bytes posteriores al ZIP; el paquete instalable es el ZIP estricto |
| Instalación en Claude Desktop | MCPB 0.2.2 instalado; login, selección de liga y consultas privadas confirmados por el usuario |
| Asistente 0.3.0 | Diseño autocontenido, CSP, aviso no oficial, lenguaje neutral y ausencia de recursos remotos verificados; instalación final pendiente |

## Pendientes

- Comparar exhaustivamente con la aplicación todos los importes privados.
- Instalar el MCPB 0.3.0 final en un perfil limpio de Claude Desktop.
- Integrar los contratos Advisor en el MCP y comprobar su procedimiento en hosts reales.
- Revalidar formato de firma, privacidad, seguridad y condiciones del servicio antes de una release
  pública.

Las pruebas automáticas no sustituyen la comparación manual. Cada usuario puede generar un
diagnóstico actual sin modificar documentación versionada:

```bash
mkdir -p .local
uv run biwenger diagnose --report .local/VALIDATION.md
```
