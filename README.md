# Biwenger MCP

MCP local y no oficial para consultar una liga de **LaLiga con fichajes Clásica** desde Claude Desktop o Codex. Lee plantilla, alineación, presupuesto, mercado, ofertas, jugadores y próxima jornada. No contiene herramientas para pujar, comprar, vender, aceptar ofertas ni cambiar la alineación.

> Estado: beta privada. Los endpoints de Biwenger no forman parte de una API pública estable y pueden cambiar. Revisa las condiciones de uso antes de distribuir el proyecto.

## Instalación sencilla en Claude Desktop

La extensión `biwenger-mcp-0.3.0.mcpb` usa el runtime `uv` administrado por Claude Desktop. En macOS no hace falta instalar Python ni abrir una terminal.

1. Descarga el `.mcpb` y su archivo `.sha256`.
2. Abre **Claude Desktop → Settings → Extensions → Advanced settings → Install Extension**.
3. Instala el archivo y pide a Claude que ejecute `connect_biwenger`.
4. Introduce en la página local tu correo y la **contraseña propia de Biwenger**.
5. Elige una liga compatible y reinicia la extensión.
6. Ejecuta `get_context` y comprueba que liga y puntuación sean correctas.

El asistente tiene una identidad visual propia, indica de forma visible que es un proyecto no oficial y no carga imágenes, fuentes ni código desde servidores externos. Las cuentas creadas con Google, Apple o Facebook pueden establecer una contraseña propia mediante la [recuperación oficial de Biwenger](https://www.biwenger.com/faq/cuentas-contrasenas-combinar-cuentas/). Nunca introduzcas la contraseña de esos proveedores en esta extensión.

Consulta la [guía detallada](docs/INSTALL_CLAUDE.md), la [política de privacidad](docs/PRIVACY.md) y el [modelo de amenazas](docs/THREAT_MODEL.md).

## Qué sistemas admite

La liga debe pertenecer a LaLiga, usar **fichajes Clásica** (`marketMode: classic`) y uno de los siete sistemas de puntuación predefinidos por Biwenger:

| `scoreID` | Sistema |
|---:|---|
| 1 | Diario AS |
| 2 | SofaScore |
| 3 | Estadísticas |
| 5 | Media AS y SofaScore |
| 6 | Biwenger Social |
| 7 | Feeberse Score |
| 8 | Media AS y Feeberse |

Se rechazan por ahora las puntuaciones personalizadas, otros sistemas de fichajes y otras competiciones. Cada respuesta identifica el `scoreID`, el nombre del sistema y cuándo se obtuvieron sus fuentes. En la API actual, una liga normal usa `mode: league` y `type: normal`; la opción «Clásica» de la aplicación se encuentra en `marketMode`.

## Herramientas

| Herramienta | Función |
|---|---|
| `connect_biwenger` | Abre el asistente local para conectar o renovar la sesión. |
| `disconnect_biwenger` | Abre una confirmación local para eliminar la sesión. |
| `get_context` | Liga, competición, temporada, puntuación y conexión. |
| `get_my_team` | Plantilla enriquecida y alineación visible. |
| `get_budget` | Saldo y puja máxima. |
| `get_market` | Jugadores disponibles, precios y vendedores visibles. |
| `get_received_offers` | Ofertas recibidas, sin aceptarlas. |
| `search_players` | Búsqueda paginada por nombre, posición y precio. |
| `get_player` | Ficha, partidos recientes, noticias e histórico de precios. |
| `get_next_round` | Próximo inicio de jornada que Biwenger proporcione. |
| `get_market_evolution` | Evolución global del mercado de LaLiga. |

Al arrancar se ejecuta un diagnóstico acotado. Solo se registran las consultas deportivas cuyo contrato se haya verificado; conexión y desconexión siempre están disponibles. Tras conectar por primera vez hay que reiniciar la extensión para repetir ese diagnóstico con la sesión nueva.

## Seguridad y datos

- El asistente escucha solo en `127.0.0.1`, usa nonce, caduca en diez minutos, limita los cuerpos y no registra credenciales.
- La contraseña se usa exclusivamente para `POST /api/v2/auth/login` y se descarta después.
- El token se guarda en el almacenamiento seguro del sistema; la primera versión para macOS utiliza su Llavero. El archivo de preferencias no contiene secretos.
- El transporte deportivo permite únicamente `GET` contra hosts y rutas cerradas.
- No se siguen redirecciones ni proxies del entorno y se limitan tiempos, reintentos y tamaños de respuesta.
- Los campos ausentes se devuelven como desconocidos; no se convierten en cero.
- Nombres, noticias y textos de terceros se tratan como datos no fiables.

El [diagrama del flujo de datos](docs/ARCHITECTURE.md) explica los límites entre el host, el proceso local, el llavero y Biwenger.

## V2 — Agent Advisor

V2 está en desarrollo sobre una arquitectura *host-native*. Claude Desktop, Codex u otro host
compatible con MCP aportará el modelo y el bucle de herramientas mediante el acceso que ya utiliza
el usuario, por ejemplo su suscripción. El proyecto aportará estrategias tipadas, procedimientos
reutilizables y políticas deterministas en Python. Biwenger Advisor no solicita ni almacena una
clave adicional de modelos y no factura llamadas: el acceso y los posibles costes dependen del host
elegido.

El primer milestone incorpora únicamente la base de contratos en [`advisor/`](advisor/): todavía
no registra herramientas nuevas ni ejecuta recomendaciones. En PR 2, el mismo servidor MCP
expondrá de forma aditiva los esquemas, validadores y recibos temporales de observación. Las
decisiones y los límites están en
[ADR-001](docs/adr/0001-host-native-advisor.md), la
[arquitectura consolidada](docs/ARCHITECTURE.md) y la
[política de privacidad](docs/PRIVACY.md#v2-agent-advisor).

El Advisor seguirá siendo exclusivamente de consulta. Un informe declarará siempre
`read_only: true` y `executable: false`; las acciones humanas y aprobaciones pertenecen a V3.

## Desarrollo

Requiere `uv` para trabajar desde el repositorio:

```bash
uv sync --all-groups
uv run pytest
uv run ruff check src tests scripts mcpb_server.py
```

Consultas desde terminal:

```bash
uv run biwenger connect
uv run biwenger diagnose
uv run biwenger query get_context
uv run biwenger query search_players --arguments '{"query":"Álvaro","limit":5}'
```

Para una instalación nueva, `connect` usa el llavero y guarda preferencias en:

```text
~/Library/Application Support/Biwenger MCP/settings.json
```

### Compatibilidad con la sesión antigua de Codex

Un archivo `.local/session.json` ya existente no se migra ni se borra. Solo se carga cuando se pasa explícitamente:

```bash
uv run biwenger --config .local/session.json diagnose
uv run biwenger --config .local/session.json serve
```

Ese modo conserva el comportamiento anterior y su token en archivo con permisos `600`. No publiques `.local/`.

## Construir el MCPB

Instala la herramienta oficial y ejecuta el constructor cerrado:

```bash
npm install -g @anthropic-ai/mcpb
uv run python scripts/build_mcpb.py
```

El script:

1. copia a una carpeta temporal solo el manifiesto, código, lockfile, icono, licencia y documentación pública permitidos;
2. valida y empaqueta con MCPB;
3. compara todos los miembros del ZIP con la lista esperada;
4. conserva el `.mcpb` instalable como ZIP estricto y genera su SHA-256;
5. crea por separado una copia `-dev-signed.mcpb` y verifica criptográficamente su firma de desarrollo.

La copia firmada de desarrollo no se instala: la versión actual de Claude Desktop rechaza los bytes PKCS#7 añadidos después del ZIP durante la vista previa. La salida principal sin ese sufijo es el paquete instalable. Todo queda en `dist/`, que no se versiona. Para una release pública debe revisarse de nuevo la compatibilidad de firma y adjuntar también el [registro de cambios](CHANGELOG.md).

## Validación real

Antes de considerar estable una versión:

- compara liga, puntuación y temporada con Biwenger;
- compara plantilla y alineación;
- compara saldo y puja máxima;
- compara jugadores y precios del mercado;
- prueba sesión caducada, reconexión y desconexión;
- instala el `.mcpb` en un perfil limpio de Claude Desktop;
- revisa seguridad, privacidad y condiciones vigentes del servicio.

Las pruebas automatizadas usan respuestas sintéticas anonimizadas. No sustituyen esta comparación manual.
El estado de las suites y capacidades comprobadas está en [Pruebas y validación](docs/TESTING.md).

## Próxima entrega

La siguiente entrega de V2 probará cómo exponer al host los esquemas, la validación de contratos y
los recibos temporales de observación desde el mismo MCP. Se revisará antes de implementar las
señales financieras y el procedimiento completo del Market Advisor.

El análisis de rivales permanece en el roadmap posterior: añadirá `get_league_standings`,
`list_league_members` y `get_league_team(member_id)` sin devolver correo, saldo, dispositivos ni
otros datos de cuenta.

## Licencia y atribución

[MIT](LICENSE). Proyecto no afiliado, patrocinado ni respaldado por Biwenger o Diario AS. “Biwenger” y las marcas relacionadas pertenecen a sus titulares.
