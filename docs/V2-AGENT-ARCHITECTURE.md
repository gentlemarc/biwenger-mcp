# Arquitectura V2 — Agent Advisor

## Responsabilidades

| Componente | Responsabilidad | Límite |
|---|---|---|
| Host compatible con MCP | Interpretar el objetivo, elegir consultas y redactar | Una respuesta libre no obtiene garantías de conformidad |
| Servidor Biwenger MCP | Obtener datos y exponer capacidades Advisor por etapas | No ejecuta pujas, ventas ni alineaciones en V2 |
| Biblioteca `advisor` | Definir contratos y, después, cálculos y políticas puras | No importa el cliente Biwenger, MCP ni SDKs de modelos |
| Procedimiento Advisor | Definir orden, evidencia, presupuestos y fallos | No accede directamente a Biwenger |
| Políticas Python | Calcular y validar restricciones críticas | No inventan datos ni delegan reglas financieras al modelo |

## Límites de componentes

```mermaid
flowchart LR
    U[Usuario y estrategia] --> H[Claude, Codex u otro host]
    H -->|stdio MCP| S[Servidor Biwenger MCP]
    S -->|GET permitidos| B[Biwenger]
    S -->|import Python| A[Biblioteca advisor]
    A -->|procedimiento y validación| S
    S -->|datos y resultados tipados| H
    H --> R[Respuesta o AdvisorReport validado]
```

El host nunca necesita importar código del repositorio. El servidor existente será la única
superficie MCP y la única interfaz hacia Biwenger. La biblioteca `advisor` no abre red ni procesos y
puede probarse por separado.

## Flujo previsto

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

Este flujo será una especificación para el host, no un `StateGraph` ejecutado por el repositorio. La
evidencia base exige `get_context`, `get_my_team`, `get_budget` y `get_market`. Solo las nueve
herramientas deportivas de consulta pueden aparecer en un `ProcedureManifest`.

`ProcedureBudgets` contiene límites normativos: evidencia de hasta cinco minutos, diez consultas
suplementarias, ocho fichas individuales, páginas de 100 y mercado de hasta 300 entradas. No se
presentan como configuración de runtime porque el bucle pertenece al host. Una ejecución solo podrá
declararse conforme cuando el procedimiento y los validadores puedan comprobar los límites que
afectan al informe; los límites no observables seguirán siendo guía operativa, no control de
seguridad.

## Contrato de conformidad

Un objeto Pydantic válido garantiza forma, tipos, flags de solo lectura, fuentes enlazadas y unas
invariantes mínimas de estado. Esa validación solo demuestra coherencia interna: el host todavía
podría inventar un ID o un valor coherente consigo mismo.

PR 2 hará que el mismo proceso MCP emita un ID opaco por observación y conserve durante un tiempo
breve un recibo normalizado y acotado. La validación final rechazará IDs desconocidos o caducados.
PR 3 añadirá la comparación de campo, jugador y valor contra esos recibos, además de las políticas
de negocio que necesitan combinar mercado, plantilla y presupuesto. Los recibos no se persistirán
ni contendrán credenciales o cuerpos HTTP sin procesar.

Solo el resultado aceptado por el validador determinista y acompañado por su versión será un
`AdvisorReport` conforme. El texto que un host genere sin esa validación podrá ser útil, pero no
deberá presentarse con esa garantía.

## Milestones revisados

1. **PR 0 — Base Git:** historia lineal y suite V1 verificada.
2. **PR 1 — Contratos:** paquete puro, estrategia, presupuestos, evidencia, informe, ADR y CI.
3. **PR 2 — Integración host:** exponer desde el mismo MCP los esquemas, validadores de contratos,
   metadatos de capacidades y recibos temporales de observación, sin cliente directo de Biwenger.
4. **PR 3 — Market Capital:** señales, preselección y políticas financieras puras.
5. **PR 4 — Procedimiento portable:** registrar instrucciones canónicas y adaptadores finos para
   los hosts compatibles elegidos.
6. **PR 5 — Evaluación host-native:** escenarios sintéticos y pruebas manuales en Claude/Codex.
7. **PR 6 — Distribución y documentación:** instalación conjunta y validación real voluntaria.

Un adaptador autónomo mediante `ModelPort` queda fuera de V2. Solo se reconsiderará para un caso de
ejecución sin host interactivo y se distribuirá como dependencia opcional.
