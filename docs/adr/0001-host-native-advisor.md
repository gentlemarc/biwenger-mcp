# ADR-001: Market Advisor ejecutado por el host MCP

- Estado: aceptado
- Fecha: 2026-09-05
- Alcance: V2, exclusivamente de consulta

La composición vigente del sistema se mantiene en la
[arquitectura consolidada](../ARCHITECTURE.md).

## Contexto

V1 ofrece un MCP local que autentica una cuenta de Biwenger, conserva su sesión de forma local y
expone nueve herramientas deportivas de consulta. V2 debe añadir un Market Advisor capaz de
trabajar con una estrategia explícita sin acceder directamente a la API de Biwenger ni añadir
acciones de puja, venta o alineación.

El diseño inicial proponía un CLI con un modelo contratado mediante API. Eso convertiría una clave
y facturación separadas en requisitos del proyecto, aunque el usuario ya tuviera Claude Desktop,
Codex u otro host compatible con MCP.

## Decisión

La experiencia principal de V2 se ejecutará dentro del host MCP elegido por el usuario:

```mermaid
flowchart LR
    U[Usuario + StrategyProfile] --> H[Host compatible con MCP]
    H <-->|stdio| M[MCP de Biwenger]
    M --> B[Biwenger]
    M <-->|contratos y políticas| A[Biblioteca advisor]
    H --> R[AdvisorReport de solo lectura]
```

El host aporta el modelo, la conversación y el bucle de llamadas. El MCP actual sigue siendo la
única interfaz con Biwenger. `advisor` es una biblioteca de dominio pura. En PR 2, el **mismo
servidor Biwenger MCP** expondrá de forma aditiva los esquemas, validadores de contratos y recibos
de observación. No se creará un segundo MCP ni un canal directo desde Advisor a Biwenger.

Esta separación sigue la arquitectura de MCP: el host coordina el modelo y los servidores exponen
capacidades concretas. Véase la
[arquitectura de la especificación MCP](https://modelcontextprotocol.io/specification/2025-11-25/architecture).

El proyecto no solicita ni almacena una clave adicional de un proveedor de modelos y no factura
llamadas de modelo. El acceso disponible y sus posibles costes dependen del host que el usuario
elija. V2 no incorpora SDKs de OpenAI, Anthropic u otros proveedores, LangGraph, MCP Sampling, RAG
ni una arquitectura multiagente.

## Contratos estables

PR 1 fija cinco contratos versionados o embebidos:

1. `MarketCapitalStrategy`, con objetivo, horizonte de 14 a 28 días, riesgo, moneda, caja mínima,
   protegidos por ID y límite global de recomendaciones.
2. `ProcedureManifest`, con esquema de entrada/salida, recurso empaquetado y una lista cerrada de
   herramientas deportivas de consulta.
3. `ProcedureBudgets`, con límites normativos de evidencia, mercado y consultas suplementarias.
4. `EvidenceRef`, enlazado a una `SourceObservation` identificada y fechada.
5. `AdvisorReport`, que siempre declara `read_only=true` y `executable=false`.

Pydantic valida la estructura y la coherencia interna de las referencias. Por sí solo no demuestra
que un ID o valor proceda de una llamada MCP real. PR 2 añadirá recibos emitidos por el servidor y
PR 3 comprobará contra ellos los valores usados por las políticas financieras.

## Superficie MCP y procedimiento portable

La fuente de verdad será un procedimiento neutral, versionado y validado mediante
`ProcedureManifest`. Las integraciones de cada host serán adaptadores finos; una skill de Codex o
instrucción equivalente no duplicará reglas de negocio. PR 2 preparará la frontera del mismo
servidor con:

- esquemas versionados, allowlist de herramientas y límites normativos;
- validación y normalización de `MarketCapitalStrategy`;
- validación estructural de borradores de `AdvisorReport`;
- identificadores opacos para las observaciones deportivas y un registro temporal y acotado en
  memoria que permita comprobar su procedencia;
- metadatos de versión de los contratos.

PR 3 incorporará las señales y políticas financieras. PR 4 registrará entonces las instrucciones
canónicas como capacidad MCP de solo lectura y añadirá adaptadores finos para los hosts elegidos.
La decisión de usar el mismo servidor y la misma biblioteca de dominio ya queda fijada en este ADR.

## Aplicación de políticas

Las instrucciones ayudan al host, pero no forman una barrera de seguridad. Python debe validar:

- caja mínima y gasto conjunto de compras;
- puja máxima y precios desconocidos;
- pertenencia al mercado o a la plantilla;
- jugadores protegidos;
- evidencia mínima, procedencia y antigüedad;
- límite total de recomendaciones.

Los IDs declarados por el host no se considerarán prueba. Para aceptar una referencia, el validador
deberá encontrar un recibo vigente emitido por el mismo proceso MCP y hacer coincidir herramienta,
fecha, jugador, campo y valor normalizado. Los recibos caducarán con el presupuesto de antigüedad,
tendrán un máximo acotado y no se escribirán en disco.

Solo una salida aceptada por el validador determinista correspondiente puede denominarse
`AdvisorReport` conforme. El host puede redactar una respuesta libre sin invocar ese validador,
pero esa respuesta no tiene las garantías del contrato. En V3, toda escritura se situará detrás de
políticas y aprobación humana dentro del límite de ejecución controlado por el proyecto.

## Privacidad y límites de confianza

Correo, contraseña, token y cabeceras de sesión quedan fuera de los contratos Advisor. La
contraseña conserva su recorrido navegador local → Biwenger y el token conserva almacén seguro →
Biwenger.

La estrategia y los resultados deportivos sí llegan al host. Según el producto y su configuración,
pueden procesarse fuera del ordenador y conservarse en historial o trazas del proveedor. El
proyecto no opera un backend, no recibe esos datos y no añade telemetría. El usuario debe revisar
los controles y condiciones del host que elija.

Los nombres, noticias y demás texto procedente de Biwenger se tratarán como datos no fiables. Las
allowlists y políticas Python nunca se derivarán de ese texto y el procedimiento no visitará sus
enlaces. Sigue existiendo riesgo residual de que ese contenido intente influir en el modelo del
host; la validación determinista limita sus efectos sobre un informe conforme.

## Alternativas descartadas en V2

- **Runner propio con API de modelo:** añade credenciales, coste y otro procesador de datos sin
  mejorar la experiencia interactiva principal.
- **Segundo MCP para Advisor:** complica instalación y coordinación sin crear un límite útil.
- **LangGraph:** V2 no necesita persistencia, recuperación o interrupciones duraderas.
- **MCP Sampling:** no es necesario cuando el host ya aporta el modelo.
- **Skills específicas como fuente de verdad:** duplicarían reglas entre hosts.
- **Multiagente o RAG:** no existe todavía un problema que justifique su coste conceptual.

## Consecuencias

Ventajas:

- aprovecha la interfaz y el acceso del host que el usuario ya ha elegido;
- el proyecto no añade claves, SDKs ni facturación de un proveedor de modelos;
- mantiene Biwenger detrás de MCP;
- contratos y políticas son verificables offline.

Límites:

- el orden de llamadas y la redacción pueden variar entre hosts y modelos;
- V2 no ofrece ejecución autónoma, programada o recuperable;
- MCP no obliga al host a invocar una validación final;
- los datos deportivos pueden procesarse en la infraestructura del host.

## Evolución futura

Los contratos no importan tipos de Claude, Codex, MCP o SDKs de modelos. Si más adelante se necesita
ejecución sin un host interactivo, podrá añadirse un `ModelPort` opcional con adaptadores instalables
por separado. No forma parte de la ruta predeterminada de V2.

V3 podrá añadir contratos nuevos de solicitud, aprobación, ejecución y verificación sin invalidar
las versiones V2 de estrategia, evidencia e informe.
