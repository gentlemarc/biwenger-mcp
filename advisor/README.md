# Biwenger Advisor

Base de dominio para V2 del proyecto Biwenger MCP. Esta versión contiene contratos tipados,
presupuestos normativos y ejemplos de estrategia. Todavía no ejecuta un agente ni registra
herramientas nuevas.

## Decisión de arquitectura

La experiencia principal será *host-native*: el asistente compatible con MCP que ya utiliza la
persona (por ejemplo, Claude Desktop o Codex) aporta el modelo, la conversación y el bucle de
herramientas. El proyecto aporta el MCP de Biwenger, procedimientos portables y validadores
deterministas.

Biwenger Advisor no solicita ni almacena una clave adicional de modelos y no factura llamadas. El
acceso y los posibles costes dependen del host elegido. Este paquete tampoco contiene SDKs de
modelos, cliente HTTP o acceso directo a Biwenger.

## Contratos disponibles

- `MarketCapitalStrategy`: objetivo, horizonte, riesgo, moneda, caja mínima y jugadores protegidos.
- `ProcedureManifest`: versión, esquemas y herramientas deportivas permitidas.
- `ProcedureBudgets`: límites normativos de evidencia, mercado y consultas suplementarias.
- `EvidenceRef`: hecho, origen MCP y fecha de obtención.
- `AdvisorReport`: recomendaciones `buy`, `sell` y `watch`, siempre de solo lectura y no
  ejecutables.
- `sanitize_validation_error`: resumen seguro para no devolver entradas rechazadas por el límite
  MCP futuro.

Ejemplo de estrategia:

```json
{
  "schema_version": "1",
  "name": "Capital a tres semanas",
  "objective": "maximize_squad_capital",
  "horizon_days": 21,
  "risk_profile": "balanced",
  "currency": "EUR",
  "minimum_cash": 1000000,
  "protected_player_ids": [101, 205],
  "max_recommendations": 5,
  "language": "es"
}
```

## Desarrollo

```bash
cd advisor
uv sync --all-groups
uv run pytest -q
uv run ruff check .
uv build
```

Todas las pruebas de esta base son offline. Los siguientes milestones añadirán los validadores de
negocio y el procedimiento de Market Advisor sin incorporar todavía operaciones deportivas de
escritura.

## Datos y privacidad

El proyecto no opera un backend ni recibe centralmente los datos de la liga. Al pedir un análisis,
los resultados de las herramientas MCP se entregan al host elegido y pueden ser procesados o
conservados según sus condiciones. Las credenciales de Biwenger permanecen fuera de estos
contratos y nunca deben incluirse en una estrategia, evidencia o informe.
