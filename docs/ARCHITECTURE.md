# Arquitectura y flujo de datos

Este documento describe el MCP de consulta que funciona actualmente y la evolución V2 del Agent
Advisor. Las razones de la decisión host-native se conservan en el
[ADR 0001](adr/0001-host-native-advisor.md).

## MCP local actual (V1)

```mermaid
flowchart LR
    U[Usuario] -->|correo y contraseña Biwenger| B[Navegador 127.0.0.1]
    B -->|formulario con nonce| W[Asistente local MCP]
    W -->|POST login; contraseña efímera| A[biwenger.as.com]
    A -->|token de sesión| W
    W -->|token| K[Almacenamiento seguro]
    W -->|liga y puntuación sin secretos| C[Preferencias locales]
    H[Host compatible con MCP] -->|herramientas MCP stdio| M[Servidor Biwenger MCP]
    K -->|token al iniciar| M
    C -->|contexto de liga| M
    M -->|GET privados permitidos| A
    M -->|GET catálogo y mercado global| P[cf.biwenger.com]
    A -->|datos de liga| M
    P -->|datos públicos| M
    M -->|JSON identificado y fechado| H
    H <-->|contexto y respuesta según configuración| AI[Servicio de inferencia del host]
```

Claude Desktop administra `uv`, crea el entorno Python de la extensión y ejecuta
`mcpb_server.py` por `stdio`. No hay un servidor remoto del proyecto. El pequeño servidor HTTP
solo existe durante la conexión o desconexión, escucha en loopback y se cierra al completar la
operación o caducar.

El host recibe los resultados MCP. Dependiendo del producto y su configuración, puede procesarlos
en un servicio de inferencia externo y conservar conversación o trazas. Ese servicio no pertenece
al proyecto y no recibe directamente el token, la contraseña ni las cabeceras de Biwenger. La
política aplicable es la del host elegido por el usuario.

Las consultas deportivas pasan por una lista cerrada de rutas y métodos. El catálogo público se
solicita con el `scoreID` de la liga activa. Cada resultado incluye competición, ID y nombre de
puntuación, momento de obtención y advertencias aplicables.

## Agent Advisor V2

V2 permanece en desarrollo y es exclusivamente de consulta. El host aporta el modelo, la
conversación y el bucle de herramientas. El mismo servidor MCP seguirá siendo la única superficie
hacia el host y la única interfaz con Biwenger.

El proyecto no solicita ni almacena una clave adicional de un proveedor de modelos y no factura
llamadas. El acceso y sus posibles costes dependen del host elegido. V2 no añade un segundo MCP,
SDKs de modelos, LangGraph, RAG ni una arquitectura multiagente.

### Responsabilidades

| Componente | Responsabilidad | Límite |
|---|---|---|
| Host compatible con MCP | Interpretar el objetivo, elegir consultas y redactar | Una respuesta libre no obtiene garantías de conformidad |
| Servidor Biwenger MCP | Obtener datos y exponer capacidades Advisor por etapas | No ejecuta pujas, ventas ni alineaciones en V2 |
| Biblioteca `advisor` | Definir contratos y, después, cálculos y políticas puras | No importa el cliente Biwenger, MCP ni SDKs de modelos |
| Procedimiento Advisor | Definir orden, evidencia, presupuestos y fallos | No accede directamente a Biwenger |
| Políticas Python | Calcular y validar restricciones críticas | No inventan datos ni delegan reglas financieras al modelo |

```mermaid
flowchart LR
    U[Usuario y estrategia] --> H[Claude, Codex u otro host]
    H -->|stdio MCP| S[Servidor Biwenger MCP]
    S -->|GET permitidos| B[Biwenger]
    S -->|import Python| A[Biblioteca advisor]
    A -->|contratos, procedimiento y validación| S
    S -->|datos y resultados tipados| H
    H --> R[Respuesta o AdvisorReport validado]
```

El host no necesita importar código del repositorio. La biblioteca `advisor` no abre red ni
procesos y puede probarse por separado.

### Procedimiento Market Advisor

```text
VALIDATE_STRATEGY
  → DISCOVER_CAPABILITIES
  → COLLECT_BASELINE
  → SELECT_CANDIDATES
  → COLLECT_OPTIONAL_EVIDENCE
  → DRAFT_PLAN
  → APPLY_DETERMINISTIC_POLICIES
  → VALIDATE_AND_RENDER_ADVISOR_REPORT
```

El flujo será una especificación para el host, no un `StateGraph` ejecutado por el repositorio. La
evidencia base exige `get_context`, `get_my_team`, `get_budget` y `get_market`. Solo las nueve
herramientas deportivas de consulta pueden aparecer en un `ProcedureManifest`.

`ProcedureBudgets` establece evidencia de hasta cinco minutos, diez consultas suplementarias,
ocho fichas individuales, páginas de 100 y un mercado de hasta 300 entradas. Son límites
normativos, no configuración de runtime, porque el bucle pertenece al host. Los límites que no
puedan comprobar los validadores serán guía operativa y no se presentarán como controles de
seguridad.

### Contratos y conformidad

La base V2 contiene cinco contratos:

1. `MarketCapitalStrategy`: objetivo, horizonte, riesgo, moneda, caja mínima, jugadores protegidos
   y límite de recomendaciones.
2. `ProcedureManifest`: esquemas, recurso empaquetado y allowlist de herramientas deportivas.
3. `ProcedureBudgets`: límites normativos de evidencia, mercado y consultas suplementarias.
4. `EvidenceRef`: campo y valor enlazados a una `SourceObservation` identificada y fechada.
5. `AdvisorReport`: informe que declara siempre `read_only=true` y `executable=false`.

Pydantic garantiza forma, tipos, flags de solo lectura, referencias internas y unas invariantes
mínimas de estado. Esa validación no demuestra por sí sola que el host haya obtenido un ID o valor
mediante una llamada MCP real.

PR 2 hará que el mismo proceso MCP emita un ID opaco por observación y conserve durante un tiempo
breve un recibo normalizado y acotado. La validación rechazará IDs desconocidos o caducados. PR 3
comparará campo, jugador y valor contra esos recibos y añadirá las políticas que combinan mercado,
plantilla y presupuesto. Los recibos no se persistirán ni contendrán credenciales o cuerpos HTTP
sin procesar.

Solo un resultado aceptado por el validador determinista y acompañado por su versión será un
`AdvisorReport` conforme. El texto que un host genere sin esa validación puede ser útil, pero no
tiene esa garantía.

La estrategia y los datos deportivos necesarios llegan al host y pueden procesarse fuera del
ordenador según su configuración. Los nombres, noticias y demás texto de Biwenger se consideran no
fiables; las allowlists y políticas Python nunca se derivan de ellos. Los límites detallados están
en la [política de privacidad](PRIVACY.md) y el [modelo de amenazas](THREAT_MODEL.md).

### Evolución prevista

1. **PR 0 — Base Git:** historia lineal y suite V1 verificada.
2. **PR 1 — Contratos:** paquete puro, estrategia, presupuestos, evidencia, informe, ADR y CI.
3. **PR 2 — Integración host:** exponer desde el mismo MCP esquemas, validadores de contratos,
   metadatos de capacidades y recibos temporales de observación.
4. **PR 3 — Market Capital:** señales, preselección y políticas financieras puras.
5. **PR 4 — Procedimiento portable:** registrar instrucciones canónicas y adaptadores finos para
   los hosts compatibles elegidos.
6. **PR 5 — Evaluación host-native:** escenarios sintéticos y pruebas manuales en Claude/Codex.
7. **PR 6 — Distribución:** instalación conjunta y validación real voluntaria.

Un adaptador autónomo mediante `ModelPort` queda fuera de V2. Solo se reconsiderará para un caso de
ejecución sin host interactivo y se distribuiría como dependencia opcional. V3 podrá incorporar
herramientas de escritura únicamente tras políticas deterministas y aprobación humana.
