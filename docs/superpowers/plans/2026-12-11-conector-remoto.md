# Conector remoto de Biwenger MCP: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Servir las herramientas de consulta de Biwenger MCP por HTTP desde Google Cloud Run, detrás de un secreto de acceso, para usarlas como conector personalizado de Claude en web y móvil.

**Architecture:** Un subpaquete nuevo `biwenger_mcp.remote` añade un modo remoto sin tocar el local. Una cerradura ASGI identifica al usuario de cada petición; un almacén de sesiones y un registro dan un `BiwengerClient` por usuario; `build_server` aprende a resolver el cliente por petición. La sesión de Biwenger se crea con un login por terminal y llega al servicio como secreto en una variable de entorno.

**Tech Stack:** Python 3.11+, `mcp==2.1.1` (`MCPServer.streamable_http_app`), Starlette y uvicorn (ya vienen con `mcp`), `httpx`, `pydantic`, `uv`, `pytest`, `ruff`, Docker, Cloud Run, Secret Manager.

**Spec:** `docs/superpowers/specs/2026-12-11-conector-remoto-design.md`. Léela antes de empezar cualquier tarea.

## Global Constraints

- Rama `remote-connector`. Nunca se toca `main`.
- Sin dependencias nuevas en `pyproject.toml`. `uvicorn` y `starlette` llegan como dependencias de `mcp==2.1.1`.
- Todo el código remoto vive en `src/biwenger_mcp/remote/`. El `.mcpb` solo empaqueta `src/biwenger_mcp/*.py`, así que el paquete local no cambia.
- El modo local no cambia de comportamiento: `uv run pytest` pasa entero tras cada tarea, sin editar tests existentes salvo donde una tarea lo diga.
- Tras cada tarea: `uv run ruff check src tests scripts mcpb_server.py` sin errores.
- Token de Biwenger, contraseña y clave de acceso nunca aparecen en salida estándar, registros, mensajes de error, respuestas de herramientas, repo ni imagen.
- Solo lectura: no se añade ningún método HTTP distinto de `GET` contra Biwenger, salvo el `POST` de login que ya existe.
- Si Biwenger bloquea (403 o sin respuesta repetida), se para. Nada de proxies, rotación de IP ni cabeceras que imiten a la app.
- Textos para el usuario en español, como el resto del proyecto. Identificadores en inglés.
- Las fixtures nuevas (`session_record`, `store`, `two_user_store`, clientes de prueba, etc.) se añaden a `tests/conftest.py` o al fichero de test que las usa, con datos sintéticos como los existentes. El usuario de prueba se llama `marc`. No se cambian las fixtures que ya hay.
- Región `europe-southwest1`. Mínimo 0 instancias, máximo 1.
- La clave de acceso tiene 32 caracteres como mínimo.
- Cada commit termina con estas dos líneas:

  ```
  Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_012vv2p7UBxGKfPi4HpqMNrx
  ```

## Decisiones que concretan la spec

La spec dejaba estas cosas a quien construyera. Quedan fijadas aquí.

1. **La sesión llega por variable de entorno, no por fichero montado.** La spec (7.4) proponía montar el secreto como fichero y usar `BIWENGER_CONFIG`. El lector actual rechaza enlaces simbólicos y exige permisos 600, y los secretos montados no garantizan ninguna de las dos cosas. Cloud Run inyecta el secreto en `BIWENGER_SESSION_JSON` y el modo remoto lo lee de ahí. El lector de ficheros local no se relaja.
2. **Rechazo con 404 y cuerpo vacío**, no 401. Un 401 haría que Claude intente un login OAuth que no existe.
3. **Protección de reenlace DNS del SDK desactivada en remoto.** Está pensada para servidores en `localhost`. Aquí el servicio es público por HTTPS y la defensa es la cerradura.
4. **Registro de accesos de uvicorn apagado**, para que en modo B la clave no salga en los registros de la aplicación.
5. **Diagnóstico de arranque: se mantiene**, con la sesión del usuario configurado. En la Tarea 7 se mide el arranque en frío; si pasa de 10 segundos se avisa a Marc en vez de decidir por él.
6. **Paso cero como job de Cloud Run** con la misma imagen, no como contenedor aparte.
7. **Comando propio `biwenger-remote`** en vez de ampliar `biwenger`, para no meter comandos remotos en el `.mcpb`.

## Mapa de ficheros

| Fichero | Responsabilidad |
|---|---|
| `src/biwenger_mcp/remote/__init__.py` | Marca el subpaquete. Vacío salvo docstring |
| `src/biwenger_mcp/remote/sessions.py` | Documento de sesión, almacén de sesiones, registro de clientes por usuario |
| `src/biwenger_mcp/remote/login.py` | Login por terminal y lectura de caducidad del token |
| `src/biwenger_mcp/remote/access.py` | Cerradura: configuración, comprobación e identidad de la petición |
| `src/biwenger_mcp/remote/app.py` | Monta servidor MCP + cerradura y lo sirve por HTTP |
| `src/biwenger_mcp/remote/cli.py` | Comando `biwenger-remote` con `login`, `probe` y `serve` |
| `src/biwenger_mcp/server.py` (modificar) | `build_server` acepta modo remoto |
| `pyproject.toml` (modificar) | Nuevo script `biwenger-remote` |
| `Dockerfile`, `.dockerignore` | Imagen para Cloud Run |
| `docs/DEPLOY_CLOUD_RUN.md` | Guía de paso cero, despliegue y renovación |
| `docs/THREAT_MODEL.md`, `docs/PRIVACY.md`, `docs/ARCHITECTURE.md`, `README.md` (modificar) | Describir los dos modos |
| `tests/test_remote_sessions.py`, `tests/test_remote_login.py`, `tests/test_remote_access.py`, `tests/test_remote_app.py` | Tests del modo remoto |

## Orden y puertas

- Tareas 1 y 2 primero. Al acabar la 2, **Marc ejecuta el paso cero en Cloud Shell**.
- Las tareas 3 a 6 se pueden escribir y probar en local mientras tanto. No se despliega nada hasta que Marc confirme que el paso cero pasa. Si no pasa, el plan termina ahí.
- La tarea 7 necesita a Marc para desplegar y probar desde Claude.

## Review Focus

Lo que la spec implica pero ningún test suyo cubre, de más a menos probable. Cada línea tiene su test en la tarea indicada.

1. **Sesión ausente o rota al arrancar** (variable sin definir, JSON inválido, faltan campos, usuario distinto del configurado): el servicio no arranca y el error no enseña el contenido. Tareas 3 y 6.
2. **Token caducado en pleno uso** (Biwenger devuelve 401): la herramienta responde con el mensaje de renovación remoto, no con "usa connect_biwenger". Tarea 5.
3. **Clave en el sitio equivocado** (cabecera en modo ruta, clave como `?key=`, clave correcta con prefijo o sufijo extra): rechazo, y la respuesta no repite la clave. Tarea 4.
4. **Dos primeras peticiones simultáneas del mismo usuario**: se crea un solo cliente. Tarea 3.
5. **Login interrumpido o fallido** (contraseña mala, ninguna liga compatible, Ctrl-C, entrada no interactiva): no queda fichero de sesión a medias. Tarea 1.

---

### Task 1: Documento de sesión y login por terminal

**Files:**
- Create: `src/biwenger_mcp/remote/__init__.py`
- Create: `src/biwenger_mcp/remote/sessions.py` (solo `SessionRecord` en esta tarea)
- Create: `src/biwenger_mcp/remote/login.py`
- Create: `src/biwenger_mcp/remote/cli.py`
- Modify: `pyproject.toml` (sección `[project.scripts]`)
- Test: `tests/test_remote_login.py`

**Interfaces:**
- Consumes: `biwenger_mcp.auth.AuthenticationClient` (`authenticate(email, password) -> AuthenticationSession`, `verify(session, choice) -> Settings`, `close()`), `AuthenticationSession.leagues: tuple[LeagueChoice, ...]`, `LeagueChoice.public() -> dict`, `biwenger_mcp.config.Settings`, `biwenger_mcp.errors.BiwengerError`.
- Produces:
  - `USER_PATTERN = r"[a-z0-9-]{1,32}"`
  - `SessionRecord` (dataclass congelada): `user: str`, `settings: Settings`, `logged_in_at: datetime`, `expires_at: datetime | None`
  - `SessionRecord.to_json() -> str` y `SessionRecord.from_json(text: str) -> SessionRecord`
  - `token_expiry(token: str) -> datetime | None`
  - `async run_login(user: str, output: Path, *, auth: AuthenticationClient | None = None, ask=input, ask_secret=getpass.getpass, now=...) -> SessionRecord`
  - Script `biwenger-remote login --user <id> --output <ruta>`

Formato JSON del documento de sesión, versión 1:

```json
{
  "version": 1,
  "user": "marc",
  "logged_in_at": "2026-12-11T13:00:00+00:00",
  "expires_at": null,
  "settings": {
    "token": "…",
    "league_id": 1,
    "user_id": 2,
    "client_version": null,
    "score_id": 2,
    "league_settings_confirmed": true
  }
}
```

- [ ] **Step 1: Tests de `SessionRecord` y `token_expiry`**

```python
def test_session_record_roundtrip(settings):
    record = SessionRecord("marc", settings, datetime(2026, 12, 11, 13, tzinfo=timezone.utc), None)
    again = SessionRecord.from_json(record.to_json())
    assert again.user == "marc"
    assert again.settings.token.get_secret_value() == settings.token.get_secret_value()
    assert again.settings.league_id == settings.league_id
    assert again.expires_at is None

@pytest.mark.parametrize("text", ["", "[]", "{}", '{"version": 2}', "no es json"])
def test_session_record_rejects_bad_documents(text):
    with pytest.raises(BiwengerError) as error:
        SessionRecord.from_json(text)
    assert error.value.code == "invalid_config"

def test_session_record_error_never_contains_token():
    text = '{"version": 1, "user": "MAL", "settings": {"token": "secreto-123"}}'
    with pytest.raises(BiwengerError) as error:
        SessionRecord.from_json(text)
    assert "secreto-123" not in str(error.value)

def test_token_expiry_reads_exp_from_jwt():
    payload = base64.urlsafe_b64encode(b'{"exp": 1800000000}').rstrip(b"=").decode()
    assert token_expiry(f"aaa.{payload}.bbb") == datetime.fromtimestamp(1800000000, timezone.utc)

@pytest.mark.parametrize("token", ["opaco", "a.b", "a.%%%.c", "a.e30.c"])
def test_token_expiry_is_none_when_unknown(token):
    assert token_expiry(token) is None
```

`settings` es la fixture existente de `tests/conftest.py`. `"e30"` es `{}` en base64: un JWT sin `exp`.

- [ ] **Step 2: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_remote_login.py -v`
Expected: FAIL por `ModuleNotFoundError: biwenger_mcp.remote`

- [ ] **Step 3: Implementar `SessionRecord` en `sessions.py` y `token_expiry` en `login.py`**

`from_json` valida `version == 1`, `user` contra `USER_PATTERN` y `settings` con `Settings.model_validate`. Cualquier fallo lanza `BiwengerError("invalid_config", "El documento de sesión no es válido.")` con `from None`. `token_expiry` no verifica la firma: solo decodifica la parte central en base64url y lee `exp` si es un entero positivo.

- [ ] **Step 4: Ejecutar y ver que pasan**

Run: `uv run pytest tests/test_remote_login.py -v`
Expected: PASS

- [ ] **Step 5: Tests de `run_login`**

Usa un doble de `AuthenticationClient` con `authenticate`, `verify` y `close` asíncronos.

```python
async def test_login_writes_session_with_600_and_no_password(tmp_path, fake_auth):
    output = tmp_path / "session.json"
    record = await run_login("marc", output, auth=fake_auth,
                             ask=answers("yo@example.com", "1"), ask_secret=lambda _: "clave-xyz")
    assert stat.S_IMODE(output.stat().st_mode) == 0o600
    text = output.read_text()
    assert "clave-xyz" not in text and "yo@example.com" not in text
    assert SessionRecord.from_json(text).user == record.user == "marc"

async def test_login_failure_leaves_no_file(tmp_path, failing_auth):
    output = tmp_path / "session.json"
    with pytest.raises(BiwengerError):
        await run_login("marc", output, auth=failing_auth,
                        ask=answers("yo@example.com"), ask_secret=lambda _: "mala")
    assert not output.exists()

async def test_login_cancelled_leaves_no_file(tmp_path, fake_auth):
    def cancel(_): raise KeyboardInterrupt
    output = tmp_path / "session.json"
    with pytest.raises(KeyboardInterrupt):
        await run_login("marc", output, auth=fake_auth, ask=cancel, ask_secret=lambda _: "x")
    assert not output.exists()

async def test_login_with_no_compatible_league_fails_cleanly(tmp_path, auth_without_leagues):
    with pytest.raises(BiwengerError) as error:
        await run_login("marc", tmp_path / "s.json", auth=auth_without_leagues,
                        ask=answers("yo@example.com"), ask_secret=lambda _: "x")
    assert error.value.code == "no_compatible_league"

async def test_login_refuses_existing_output(tmp_path, fake_auth):
    output = tmp_path / "session.json"; output.write_text("x")
    with pytest.raises(BiwengerError) as error:
        await run_login("marc", output, auth=fake_auth, ask=answers(), ask_secret=lambda _: "x")
    assert error.value.code == "output_exists"

def test_login_command_refuses_non_tty(monkeypatch, capsys):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    assert main(["login", "--user", "marc", "--output", "s.json"]) == 1
    assert "terminal_required" in capsys.readouterr().err

def test_password_is_not_an_argument_or_env():
    with pytest.raises(SystemExit):
        main(["login", "--user", "marc", "--output", "s.json", "--password", "x"])
```

- [ ] **Step 6: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_remote_login.py -v`
Expected: FAIL por `run_login` y `main` sin definir

- [ ] **Step 7: Implementar `run_login` en `login.py` y `main(argv: list[str] | None = None) -> int` en `remote/cli.py`**

`run_login` pide correo con `ask`, contraseña con `ask_secret`, autentica, lista `choice.public()` numeradas (nombre y sistema de puntuación), pide el número con `ask` (si solo hay una liga, la usa sin preguntar), llama a `verify`, calcula `token_expiry` y escribe el fichero de forma atómica con permisos 600 (fichero temporal en la misma carpeta y `os.replace`). Al terminar imprime la fecha de caducidad si se conoce, o `No se puede saber cuándo caduca este token: no lleva fecha dentro.` Siempre cierra `auth` si lo creó él. `main` sigue el patrón de errores de `biwenger_mcp/cli.py`: `BiwengerError` a stderr como JSON y código 1; `KeyboardInterrupt` devuelve 130. Añade a `pyproject.toml`: `biwenger-remote = "biwenger_mcp.remote.cli:main"`.

- [ ] **Step 8: Ejecutar todo**

Run: `uv run pytest -q` y `uv run ruff check src tests scripts mcpb_server.py`
Expected: todo PASS, incluido `tests/test_packaging.py`; ruff sin errores

- [ ] **Step 9: Commit**

```bash
git add src/biwenger_mcp/remote tests/test_remote_login.py pyproject.toml uv.lock
git commit -m "feat(remote): documento de sesión y login por terminal"
```

---

### Task 2: Paso cero: sonda, imagen y guía

**Files:**
- Modify: `src/biwenger_mcp/remote/cli.py` (subcomando `probe`)
- Create: `Dockerfile`, `.dockerignore`
- Create: `docs/DEPLOY_CLOUD_RUN.md` (solo las secciones "Antes de empezar" y "Paso cero")
- Test: `tests/test_remote_login.py` (añadir tests de la sonda)

**Interfaces:**
- Consumes: `SessionRecord.from_json`, `BiwengerClient(settings)`, `BiwengerClient.get_context() -> dict` (su `data["connection"]` vale `"connected"`, `"public_only"` o `"private_unavailable"`, y en el último caso trae `data["private_error"]["code"]`).
- Produces: `async run_probe(record: SessionRecord, *, client: BiwengerClient | None = None) -> dict` y `biwenger-remote probe`, que lee `BIWENGER_SESSION_JSON` del entorno.

Salida de la sonda, una sola línea JSON:

```json
{"public": "ok", "private": "ok", "checked_at": "…", "token_expires_at": null}
```

`public` y `private` valen `"ok"` o el `code` del `BiwengerError`. El comando devuelve 0 solo si los dos son `"ok"`.

- [ ] **Step 1: Tests de la sonda**

```python
async def test_probe_ok(client_factory, session_record):
    report = await run_probe(session_record, client=client_factory())
    assert report["public"] == "ok" and report["private"] == "ok"

async def test_probe_reports_private_block_without_leaking(blocked_private_client, session_record):
    report = await run_probe(session_record, client=blocked_private_client)
    assert report == {**report, "public": "ok", "private": "access_denied"}
    assert session_record.settings.token.get_secret_value() not in json.dumps(report)

async def test_probe_reports_public_failure(unreachable_client, session_record):
    report = await run_probe(session_record, client=unreachable_client)
    assert report["public"] == "network_error" and report["private"] == "not_checked"

def test_probe_command_needs_session_env(monkeypatch, capsys):
    monkeypatch.delenv("BIWENGER_SESSION_JSON", raising=False)
    assert main(["probe"]) == 1
```

Construye los clientes de prueba con el patrón `client_factory` de `tests/conftest.py`.

- [ ] **Step 2: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_remote_login.py -k probe -v`
Expected: FAIL por `run_probe` sin definir

- [ ] **Step 3: Implementar `run_probe` y el subcomando**

No hay reintentos propios: los del transporte existente bastan. No se añade ninguna cabecera.

- [ ] **Step 4: Ejecutar y ver que pasan**

Run: `uv run pytest tests/test_remote_login.py -v`
Expected: PASS

- [ ] **Step 5: Escribir `Dockerfile` y `.dockerignore`**

Base `python:3.12-slim`. Instala con `uv sync --frozen --no-dev` a partir de `pyproject.toml`, `uv.lock` y `src/`. Usuario sin privilegios. `ENV PYTHONUNBUFFERED=1`. `CMD ["biwenger-remote", "serve"]`. `.dockerignore` excluye como mínimo `.git`, `.local`, `.venv`, `tests`, `dist`, `docs`, `session.json`, `*.txt`, `.env*`.

- [ ] **Step 6: Comprobar que la imagen construye y no lleva secretos**

Run: `docker build -t biwenger-remote .` y `docker run --rm biwenger-remote biwenger-remote probe`
Expected: construye; la sonda sale con código 1 y un error de sesión ausente. Si no hay Docker en el entorno, dilo en el informe de la tarea en vez de darlo por comprobado.

- [ ] **Step 7: Escribir la guía del paso cero en `docs/DEPLOY_CLOUD_RUN.md`**

Para Marc, en Cloud Shell. Un comando por línea, sin tuberías, diciendo dónde se lanza cada uno y qué debe verse. Contenido, en este orden: elegir proyecto; activar las API de Cloud Run, Secret Manager, Cloud Build y Artifact Registry; clonar la rama `remote-connector`; instalar `uv`; `uv run biwenger-remote login --user marc --output session.json`; apuntar la fecha del login y la caducidad que imprima; crear el secreto `biwenger-session-marc` desde el fichero; borrar `session.json`; dar acceso al secreto a la cuenta de servicio que ejecuta el job; desplegar el job `biwenger-probe` desde el código, en `europe-southwest1`, con `BIWENGER_SESSION_JSON` tomado del secreto y el comando `biwenger-remote probe`; ejecutarlo esperando al final; leer su salida. Cierra con: qué línea JSON significa "pasa", y que ante cualquier otra cosa se para y se le cuenta a Claude sin probar rodeos. Verifica cada opción de `gcloud` en la documentación oficial de Google antes de escribirla; marca en la guía cualquiera que no hayas podido verificar.

- [ ] **Step 8: Commit**

```bash
git add src/biwenger_mcp/remote/cli.py tests/test_remote_login.py Dockerfile .dockerignore docs/DEPLOY_CLOUD_RUN.md
git commit -m "feat(remote): sonda de paso cero, imagen y guía"
```

- [ ] **Step 9: PUERTA. Marc ejecuta el paso cero**

Marc sigue la guía y pega la línea JSON de la sonda. `{"public": "ok", "private": "ok", …}` abre el despliegue de la Tarea 7. Cualquier otro resultado detiene el plan.

---

### Task 3: Almacén de sesiones y registro de clientes

**Files:**
- Modify: `src/biwenger_mcp/remote/sessions.py`
- Test: `tests/test_remote_sessions.py`

**Interfaces:**
- Consumes: `SessionRecord`, `USER_PATTERN`, `BiwengerClient`, `BiwengerError`.
- Produces:
  - `class SessionStore(Protocol)`: `def get(self, user: str) -> SessionRecord | None`
  - `class EnvSessionStore`: `__init__(self, env: Mapping[str, str])`; lee `BIWENGER_SESSION_JSON` una vez al construirse; implementa `SessionStore`
  - `class ClientRegistry`: `__init__(self, store: SessionStore, *, client_factory: Callable[[Settings], BiwengerClient] = BiwengerClient)`; `async def client(self, user: str) -> BiwengerClient`; `def record(self, user: str) -> SessionRecord`; `async def close(self) -> None`

- [ ] **Step 1: Tests**

```python
def test_env_store_returns_only_its_user(session_record):
    store = EnvSessionStore({"BIWENGER_SESSION_JSON": session_record.to_json()})
    assert store.get("marc").user == "marc"
    assert store.get("otra") is None

@pytest.mark.parametrize("env", [{}, {"BIWENGER_SESSION_JSON": ""}, {"BIWENGER_SESSION_JSON": "{roto"}])
def test_env_store_fails_closed_without_showing_content(env):
    with pytest.raises(BiwengerError) as error:
        EnvSessionStore(env)
    assert error.value.code == "invalid_config"
    assert "roto" not in str(error.value)

async def test_registry_unknown_user_is_not_configured(store):
    with pytest.raises(BiwengerError) as error:
        await ClientRegistry(store).client("otra")
    assert error.value.code == "not_configured"

async def test_registry_keeps_users_apart(two_user_store):
    registry = ClientRegistry(two_user_store)
    marc, ana = await registry.client("marc"), await registry.client("ana")
    assert marc is not ana
    assert marc.transport is not ana.transport
    assert marc.settings.league_id != ana.settings.league_id
    assert await registry.client("marc") is marc

async def test_registry_creates_one_client_under_concurrency(store):
    created = []
    registry = ClientRegistry(store, client_factory=lambda s: created.append(s) or BiwengerClient(s))
    await asyncio.gather(*(registry.client("marc") for _ in range(20)))
    assert len(created) == 1

async def test_registry_close_closes_every_client(two_user_store): ...
```

`two_user_store` es un `SessionStore` de prueba respaldado por un diccionario con dos `SessionRecord` de ligas distintas. Completa el último test comprobando que `close()` se llamó en los dos clientes.

- [ ] **Step 2: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_remote_sessions.py -v`
Expected: FAIL por nombres sin definir

- [ ] **Step 3: Implementar**

`ClientRegistry` guarda un diccionario por usuario protegido por un `asyncio.Lock`. `record(user)` lanza el mismo `not_configured` que `client(user)` si no hay sesión. Mensaje de `not_configured`: `No hay una sesión de Biwenger cargada en el servidor para este usuario.`

- [ ] **Step 4: Ejecutar y ver que pasan**

Run: `uv run pytest tests/test_remote_sessions.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/biwenger_mcp/remote/sessions.py tests/test_remote_sessions.py
git commit -m "feat(remote): almacén de sesiones y cliente por usuario"
```

---

### Task 4: Cerradura

**Files:**
- Create: `src/biwenger_mcp/remote/access.py`
- Test: `tests/test_remote_access.py`

**Interfaces:**
- Consumes: `USER_PATTERN`, `BiwengerError`.
- Produces:
  - `ACCESS_HEADER = "x-api-key"`, `PATH_PREFIX = "/k/"`, `MIN_KEY_LENGTH = 32`
  - `AccessConfig` (dataclass congelada): `mode: Literal["header", "path"]`, `key: SecretStr`, `user: str`
  - `load_access_config(env: Mapping[str, str]) -> AccessConfig`, a partir de `BIWENGER_ACCESS_MODE`, `BIWENGER_ACCESS_KEY` y `BIWENGER_REMOTE_USER`
  - `current_user: ContextVar[str]`, sin valor por defecto
  - `class AccessGate`: middleware ASGI puro, `__init__(self, app, config: AccessConfig)`, `async def __call__(self, scope, receive, send)`

Comportamiento: en modo `header` la clave llega en `x-api-key` y la ruta no se toca. En modo `path` la ruta debe empezar por `/k/<clave>/`; la cerradura quita ese tramo y pasa el resto (`/k/<clave>/mcp` se convierte en `/mcp`). Con clave válida fija `current_user` al usuario de la configuración durante la llamada. Sin clave válida responde 404 con cuerpo vacío y no llama a la aplicación. Los eventos `lifespan` pasan siempre.

- [ ] **Step 1: Tests de configuración**

```python
KEY = "k" * 32

def test_config_loads_and_strips_whitespace():
    config = load_access_config({"BIWENGER_ACCESS_MODE": "header",
                                 "BIWENGER_ACCESS_KEY": KEY + "\n", "BIWENGER_REMOTE_USER": "marc"})
    assert config.key.get_secret_value() == KEY and config.user == "marc"

@pytest.mark.parametrize("env", [
    {},
    {"BIWENGER_ACCESS_MODE": "header", "BIWENGER_REMOTE_USER": "marc"},
    {"BIWENGER_ACCESS_MODE": "header", "BIWENGER_ACCESS_KEY": "k" * 31, "BIWENGER_REMOTE_USER": "marc"},
    {"BIWENGER_ACCESS_MODE": "otro", "BIWENGER_ACCESS_KEY": KEY, "BIWENGER_REMOTE_USER": "marc"},
    {"BIWENGER_ACCESS_MODE": "path", "BIWENGER_ACCESS_KEY": KEY, "BIWENGER_REMOTE_USER": "Marc!"},
    {"BIWENGER_ACCESS_MODE": "path", "BIWENGER_ACCESS_KEY": KEY + "/x", "BIWENGER_REMOTE_USER": "marc"},
])
def test_config_fails_closed(env):
    with pytest.raises(BiwengerError) as error:
        load_access_config(env)
    assert error.value.code == "invalid_config"
    assert KEY not in str(error.value)

def test_config_repr_hides_key():
    assert KEY not in repr(load_access_config(
        {"BIWENGER_ACCESS_MODE": "header", "BIWENGER_ACCESS_KEY": KEY, "BIWENGER_REMOTE_USER": "marc"}))
```

En modo `path` la clave solo admite caracteres seguros en una URL (`[A-Za-z0-9_-]`); por eso el último caso falla.

- [ ] **Step 2: Tests de la cerradura**

Usa una aplicación ASGI de prueba que responde 200 con `f"{scope['path']}|{current_user.get()}"` y un `httpx.AsyncClient` con `ASGITransport`.

```python
async def test_header_mode_accepts_valid_key(header_gate):
    r = await header_gate.post("/mcp", headers={"x-api-key": KEY})
    assert r.status_code == 200 and r.text == "/mcp|marc"

@pytest.mark.parametrize("headers", [{}, {"x-api-key": ""}, {"x-api-key": KEY[:-1]},
                                     {"x-api-key": KEY + "x"}, {"authorization": "Bearer " + KEY}])
async def test_header_mode_rejects(header_gate, headers):
    r = await header_gate.post("/mcp", headers=headers)
    assert r.status_code == 404 and r.content == b""

async def test_header_mode_ignores_key_in_path_or_query(header_gate):
    assert (await header_gate.post(f"/k/{KEY}/mcp")).status_code == 404
    assert (await header_gate.post(f"/mcp?key={KEY}")).status_code == 404

async def test_path_mode_strips_prefix(path_gate):
    r = await path_gate.post(f"/k/{KEY}/mcp")
    assert r.status_code == 200 and r.text == "/mcp|marc"

@pytest.mark.parametrize("path", ["/mcp", "/k/mcp", f"/k/{KEY[:-1]}/mcp", f"/k/{KEY}x/mcp",
                                  f"/k/{KEY}", f"/x/{KEY}/mcp", f"/k//{KEY}/mcp"])
async def test_path_mode_rejects(path_gate, path):
    r = await path_gate.post(path)
    assert r.status_code == 404 and r.content == b""

async def test_path_mode_ignores_key_in_header(path_gate):
    assert (await path_gate.post("/mcp", headers={"x-api-key": KEY})).status_code == 404

async def test_rejection_never_echoes_key(path_gate):
    r = await path_gate.post(f"/k/{KEY}x/mcp")
    assert KEY not in r.text and KEY not in str(r.headers)

async def test_user_is_not_set_outside_a_request(header_gate):
    await header_gate.post("/mcp", headers={"x-api-key": KEY})
    with pytest.raises(LookupError):
        current_user.get()

async def test_comparison_is_constant_time(monkeypatch, header_gate):
    calls = []
    real = hmac.compare_digest
    monkeypatch.setattr("biwenger_mcp.remote.access.hmac.compare_digest",
                        lambda a, b: calls.append(1) or real(a, b))
    await header_gate.post("/mcp", headers={"x-api-key": "x"})
    assert calls
```

- [ ] **Step 3: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_remote_access.py -v`
Expected: FAIL por `ModuleNotFoundError`

- [ ] **Step 4: Implementar `access.py`**

Compara siempre con `hmac.compare_digest` sobre bytes, también cuando la longitud no coincide. `AccessConfig` usa `SecretStr` para que `repr` no enseñe la clave. Restaura `current_user` con el token del `ContextVar` en un `finally`.

- [ ] **Step 5: Ejecutar y ver que pasan**

Run: `uv run pytest tests/test_remote_access.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/biwenger_mcp/remote/access.py tests/test_remote_access.py
git commit -m "feat(remote): cerradura con identidad de usuario"
```

---

### Task 5: `build_server` con modo remoto

**Files:**
- Modify: `src/biwenger_mcp/server.py`
- Test: `tests/test_remote_app.py` (crear; primeros tests)

**Interfaces:**
- Consumes: nada de otras tareas. `RemoteMode` se define aquí con funciones, para que `server.py` no importe el subpaquete remoto.
- Produces:

```python
@dataclass(frozen=True)
class RemoteMode:
    resolve: Callable[[], Awaitable[BiwengerClient]]   # cliente del usuario de la petición en curso
    session_info: Callable[[], dict]                   # {"logged_in_at": str, "expires_at": str | None}

def build_server(
    client: BiwengerClient | None, report: dict, manager: WizardManager = wizard_manager,
    *, remote: RemoteMode | None = None,
) -> MCPServer: ...
```

Con `remote=None` todo se comporta como hoy. Con `remote`:

1. Cada herramienta usa `await remote.resolve()` en lugar del `client` fijo. `client` puede ser `None`: solo sirvió para producir `report`. Sin `remote`, `client` es obligatorio como hoy.
2. No se registran `connect_biwenger` ni `disconnect_biwenger`.
3. `get_context` añade `data["session"] = remote.session_info()`.
4. Un error con `code` `auth_required` o `not_configured` sale con este mensaje exacto: `La sesión de Biwenger ha caducado o no está cargada en el servidor. Quien administra el servidor tiene que repetir el login y subir el secreto de nuevo.`
5. Las `instructions` del servidor cambian la frase de `connect_biwenger` por: `Si la sesión ha caducado, avisa de que hay que renovarla en el servidor; nunca pidas contraseñas ni tokens en el chat.`

- [ ] **Step 1: Tests**

Sigue el patrón de `tests/test_mcp.py` para listar y llamar herramientas.

```python
async def test_local_mode_is_unchanged(client_factory):
    # las mismas aserciones que test_mcp_handshake_discovery_and_structured_call,
    # llamando a build_server sin `remote`: connect_biwenger y disconnect_biwenger existen

async def test_remote_mode_hides_local_session_tools(remote_server):
    names = {tool.name for tool in await remote_server.list_tools()}
    assert "connect_biwenger" not in names and "disconnect_biwenger" not in names
    assert "get_context" in names

async def test_remote_tools_use_the_resolved_client(client_factory, settings):
    seen = []
    async def resolve():
        seen.append(1); return client_factory()
    server = build_server(None, verified_report(), remote=RemoteMode(resolve, lambda: INFO))
    await call(server, "get_context")
    await call(server, "search_players", {"query": "Álvaro"})
    assert len(seen) == 2

async def test_remote_get_context_reports_session_dates(remote_server):
    result = await call(remote_server, "get_context")
    assert result["data"]["session"] == {"logged_in_at": "2026-12-11T13:00:00+00:00", "expires_at": None}

@pytest.mark.parametrize("code", ["auth_required", "not_configured"])
async def test_remote_expired_session_has_renewal_message(code):
    async def resolve(): raise BiwengerError(code, "usa connect_biwenger")
    server = build_server(None, verified_report(), remote=RemoteMode(resolve, lambda: INFO))
    result = await call(server, "get_my_team", expect_error=True)
    assert "connect_biwenger" not in json.dumps(result, ensure_ascii=False)
    assert "repetir el login" in result["error"]["message"]

async def test_remote_401_from_biwenger_has_renewal_message(expired_client_factory):
    # transporte de prueba que devuelve 401 en los endpoints privados
    ...
    assert "repetir el login" in result["error"]["message"]

def test_remote_instructions_do_not_mention_connect(remote_server):
    assert "connect_biwenger" not in remote_server.instructions
```

Completa el test del 401 con el transporte simulado de `conftest.py`.

- [ ] **Step 2: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_remote_app.py -v`
Expected: FAIL por `RemoteMode` sin definir

- [ ] **Step 3: Implementar en `server.py`**

Un único punto `async def current() -> BiwengerClient` dentro de `build_server` que devuelve `await remote.resolve()` o el `client` fijo. Las herramientas pasan de `client.metodo` a llamar a través de `current()`. El cambio de mensaje va en `respond`. No se duplican las definiciones de herramientas.

- [ ] **Step 4: Ejecutar todo**

Run: `uv run pytest -q`
Expected: PASS, incluidos `tests/test_mcp.py` y `tests/test_packaging.py` sin editarlos

- [ ] **Step 5: Commit**

```bash
git add src/biwenger_mcp/server.py tests/test_remote_app.py
git commit -m "feat(server): modo remoto con cliente por petición"
```

---

### Task 6: Aplicación HTTP y `serve`

**Files:**
- Create: `src/biwenger_mcp/remote/app.py`
- Modify: `src/biwenger_mcp/remote/cli.py` (subcomando `serve`)
- Test: `tests/test_remote_app.py` (añadir)

**Interfaces:**
- Consumes: `load_access_config`, `AccessGate`, `current_user`, `AccessConfig` (Tarea 4); `EnvSessionStore`, `ClientRegistry` (Tarea 3); `build_server`, `RemoteMode` (Tarea 5); `biwenger_mcp.diagnostics.diagnose`.
- Produces:
  - `async def build_app(env: Mapping[str, str], *, store: SessionStore | None = None, client_factory=BiwengerClient) -> tuple[ASGIApp, MCPServer, ClientRegistry]`
  - `async def serve_http(env: Mapping[str, str]) -> None`
  - `biwenger-remote serve`

`build_app`, en este orden: carga `AccessConfig`; construye el almacén (el dado o `EnvSessionStore(env)`); comprueba que existe sesión para `config.user` y si no lanza `invalid_config`; ejecuta `diagnose` con el cliente de ese usuario bajo el mismo límite de 45 segundos y el mismo informe de reserva que `server.serve`; llama a `build_server(..., remote=RemoteMode(resolve, session_info))`, donde `resolve` es `registry.client(current_user.get())` y `session_info` sale de `registry.record(current_user.get())`; obtiene la app con `server.streamable_http_app(streamable_http_path="/mcp", stateless_http=True, json_response=True, transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))` y la envuelve en `AccessGate`.

`serve_http` ejecuta uvicorn en `0.0.0.0`, puerto `int(env.get("PORT", "8080"))`, con `access_log=False`, y cierra el registro al terminar.

- [ ] **Step 1: Tests de extremo a extremo sobre ASGI**

`httpx.ASGITransport` no ejecuta el `lifespan`: arranca el gestor de sesiones del SDK con `async with server.session_manager.run():` dentro del test. Para hablar MCP usa el cliente HTTP del SDK si admite un `httpx.AsyncClient` propio; si no, envía JSON-RPC a mano.

```python
ENV = {"BIWENGER_ACCESS_MODE": "header", "BIWENGER_ACCESS_KEY": KEY, "BIWENGER_REMOTE_USER": "marc"}

async def test_app_serves_tools_only_with_key(app_client):
    assert (await app_client.post("/mcp", json=LIST_TOOLS)).status_code == 404
    names = await list_tool_names(app_client, headers={"x-api-key": KEY})
    assert "get_context" in names and "connect_biwenger" not in names

async def test_app_call_reaches_the_user_client(app_client):
    result = await call_tool(app_client, "get_context", headers={"x-api-key": KEY})
    assert result["data"]["connection"] == "connected"
    assert result["data"]["session"]["logged_in_at"]

async def test_app_works_in_path_mode(path_app_client):
    names = await list_tool_names(path_app_client, path=f"/k/{KEY}/mcp")
    assert "get_context" in names

async def test_app_has_no_state_between_requests(app_client):
    # dos llamadas seguidas sin cabecera de sesión MCP; las dos responden
    ...

@pytest.mark.parametrize("env", [
    {**ENV, "BIWENGER_ACCESS_KEY": ""},
    {k: v for k, v in ENV.items() if k != "BIWENGER_REMOTE_USER"},
])
async def test_build_app_refuses_bad_access_config(env, store):
    with pytest.raises(BiwengerError):
        await build_app(env, store=store)

async def test_build_app_refuses_missing_session_for_user(store):
    with pytest.raises(BiwengerError) as error:
        await build_app({**ENV, "BIWENGER_REMOTE_USER": "nadie"}, store=store)
    assert error.value.code == "invalid_config"

async def test_build_app_refuses_missing_session_env():
    with pytest.raises(BiwengerError):
        await build_app(ENV)

def test_serve_command_fails_cleanly_without_config(monkeypatch, capsys):
    for name in ("BIWENGER_ACCESS_KEY", "BIWENGER_SESSION_JSON"):
        monkeypatch.delenv(name, raising=False)
    assert main(["serve"]) == 1
    assert "Traceback" not in capsys.readouterr().err
```

`test_app_call_reaches_the_user_client` es también la prueba de que `current_user` llega hasta la herramienta a través del SDK. Si falla con `LookupError`, el contexto no se propaga: para y repórtalo, no lo arregles con una variable global.

- [ ] **Step 2: Ejecutar y ver que fallan**

Run: `uv run pytest tests/test_remote_app.py -v`
Expected: FAIL por `build_app` sin definir

- [ ] **Step 3: Implementar `app.py` y el subcomando `serve`**

- [ ] **Step 4: Ejecutar todo**

Run: `uv run pytest -q` y `uv run ruff check src tests scripts mcpb_server.py`
Expected: PASS y sin errores

- [ ] **Step 5: Prueba manual en local**

Run: `BIWENGER_ACCESS_MODE=header BIWENGER_ACCESS_KEY=<32 caracteres de prueba> BIWENGER_REMOTE_USER=marc BIWENGER_SESSION_JSON='<documento sintético>' uv run biwenger-remote serve`
Expected: escucha en el puerto 8080; `curl -i -X POST localhost:8080/mcp` devuelve `404` sin cuerpo; en la salida no aparece la clave ni el token.

- [ ] **Step 6: Commit**

```bash
git add src/biwenger_mcp/remote/app.py src/biwenger_mcp/remote/cli.py tests/test_remote_app.py
git commit -m "feat(remote): aplicación HTTP sin estado y comando serve"
```

---

### Task 7: Despliegue, documentación y comprobación real

**Files:**
- Modify: `docs/DEPLOY_CLOUD_RUN.md` (completar)
- Modify: `docs/THREAT_MODEL.md`, `docs/PRIVACY.md`, `docs/ARCHITECTURE.md`, `README.md`
- Test: `tests/test_packaging.py` (añadir un test)

**Interfaces:**
- Consumes: todo lo anterior. Requiere que la puerta de la Tarea 2 haya pasado.
- Produces: servicio desplegado y conector funcionando.

- [ ] **Step 1: Test de que el `.mcpb` no arrastra el modo remoto**

```python
def test_bundle_does_not_ship_remote_mode():
    # con el mismo mecanismo que test_builder_uses_closed_file_list_and_excludes_private_paths
    assert not any("remote" in name or name in {"Dockerfile", ".dockerignore"} for name in bundle_members())
```

Run: `uv run pytest tests/test_packaging.py -v`
Expected: PASS. Si falla, corrige el empaquetado, no el test.

- [ ] **Step 2: Completar `docs/DEPLOY_CLOUD_RUN.md`**

Mismo estilo que la sección del paso cero. Añade: generar la clave de acceso a un fichero y crear el secreto `biwenger-access-key`; desplegar el servicio `biwenger-mcp` desde el código en `europe-southwest1`, con peticiones sin autenticar de Google permitidas, mínimo 0 y máximo 1 instancias, `BIWENGER_ACCESS_MODE`, `BIWENGER_REMOTE_USER=marc` y los dos secretos como variables de entorno; comprobar con `curl` que sin clave devuelve 404; añadir el conector en Claude (modo A: URL `…/mcp` y cabecera `x-api-key` si la cuenta ofrece cabeceras de petición; modo B: URL `…/k/<clave>/mcp` sin login; cambiar de modo es redesplegar con el otro `BIWENGER_ACCESS_MODE` y volver a añadir el conector); **renovar la sesión** (login, versión nueva del secreto, nueva revisión del servicio, apuntar la fecha); **rotar la clave de acceso**; borrar todo. Verifica cada opción de `gcloud` en la documentación oficial y marca la que no hayas podido verificar.

- [ ] **Step 3: Actualizar la documentación del proyecto**

`THREAT_MODEL.md`: sección nueva para el modo remoto con activos (sesión en Secret Manager, clave de acceso), límites de confianza (Claude → Cloud Run → Biwenger) y una fila por amenaza: URL pública, clave filtrada, clave en registros de Cloud Run en modo B, token en un servidor, contraseña tecleada en Cloud Shell, bloqueo de Biwenger. `PRIVACY.md` y `ARCHITECTURE.md`: dejan de afirmar que no hay servidor remoto; describen los dos modos y añaden el diagrama del remoto. `README.md`: un apartado corto "Modo remoto (experimental)" que enlaza a la guía. En todos, deja claro que el modo local no cambia.

- [ ] **Step 4: Commit**

```bash
git add docs README.md tests/test_packaging.py
git commit -m "docs: modo remoto en Cloud Run"
```

- [ ] **Step 5: Marc despliega siguiendo la guía**

Marc lo hace en Cloud Shell y pega la URL del servicio y la respuesta del `curl` sin clave.

- [ ] **Step 6: Medir el arranque en frío**

Con el servicio dormido, Marc lanza `get_context` desde Claude y dice cuánto tarda la primera respuesta. Menos de 10 segundos: se deja como está. Más: se le plantea a Marc acortar el diagnóstico de arranque antes de tocar nada.

- [ ] **Step 7: Comprobación final (criterio de "terminado" de la spec, 7.9)**

Marc añade el conector y ejecuta `get_context` desde el navegador y desde la app del móvil. Debe devolver su liga, su sistema de puntuación y el bloque `session` con la fecha del login. Se anota en `DEPLOY_CLOUD_RUN.md` qué modo de cerradura quedó en uso.

- [ ] **Step 8: Commit final y revisión de la rama**

```bash
git add docs/DEPLOY_CLOUD_RUN.md
git commit -m "docs: resultado del despliegue y modo de cerradura en uso"
```
