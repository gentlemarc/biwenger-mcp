# Despliegue en Cloud Run

Esta guía es para Marc. Tiene dos partes por ahora: "Antes de empezar" y "Paso cero". El resto se añade más adelante.

## Antes de empezar

Qué necesitas:

- Un proyecto de Google Cloud con facturación activada.
- Tu correo y tu contraseña propia de Biwenger. Si entras con Google, Apple o Facebook, primero tienes que crear una contraseña con la recuperación oficial de Biwenger.
- Abrir **Cloud Shell** (el botón con el icono de terminal arriba a la derecha en la consola de Google Cloud). Todos los comandos de esta guía se escriben ahí.

Reglas:

- Un comando por línea. Cópialo entero y pulsa Enter.
- Donde ponga `PROJECT_ID` o `PROJECT_NUMBER`, cambia esa palabra por tu valor real.
- La contraseña de Biwenger solo se escribe cuando el comando `login` la pide. Nunca en el chat.
- Si algo no sale como dice la guía, para y cuéntaselo a Claude. No pruebes rodeos.
- Un comando marcado con "(sin verificar)" no se ha podido comprobar en la documentación oficial de Google. Si da error, avisa.

## Paso cero: ¿Biwenger responde a Google Cloud?

Este paso decide si el proyecto sigue. Lanza un job de Cloud Run en la región `europe-southwest1` que hace dos consultas de solo lectura a Biwenger: una pública y otra con tu sesión. Si Biwenger bloquea las IP de Google Cloud, el proyecto se para aquí.

### 1. Elegir el proyecto

Dónde: Cloud Shell. El ID del proyecto lo ves en el selector de proyectos de la consola.

```
gcloud config set project PROJECT_ID
```

Debes ver: `Updated property [core/project].`

### 2. Activar las API

Dónde: Cloud Shell. Activa Cloud Run, Secret Manager, Cloud Build y Artifact Registry. Los nombres de estas cuatro API no salen en la página de referencia del comando (sin verificar), pero son los nombres habituales.

```
gcloud services enable run.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
```

Debes ver: `Operation ... finished successfully.` Puede tardar un minuto. Si pide autorizar, acepta.

### 3. Descargar el código

Dónde: Cloud Shell.

```
git clone --branch remote-connector https://github.com/gentlemarc/biwenger-mcp
```

Debes ver: `Cloning into 'biwenger-mcp'...`. Si pide usuario y contraseña, para y avisa a Claude.

```
cd biwenger-mcp
```

Debes ver: el prompt cambia y ahora termina en `biwenger-mcp`.

### 4. Instalar uv

Dónde: Cloud Shell. La documentación de Cloud Shell dice que `uv` ya viene instalado. Compruébalo:

```
uv --version
```

Debes ver: `uv` seguido de un número de versión. Si lo ves, pasa al paso 5.

Si dice `command not found`, instálalo en tu carpeta personal (que sí se conserva entre sesiones):

```
pip install --user uv
```

Debes ver: `Successfully installed uv-...`. Esta instalación con pip está en la documentación de uv. Que quede en `~/.local/bin` no lo he podido verificar (sin verificar).

Vuelve a comprobar:

```
uv --version
```

Si sigue diciendo `command not found`, prueba llamándolo por su ruta completa:

```
~/.local/bin/uv --version
```

Debes ver: `uv` y un número de versión. Si funciona así, en el paso 5 escribe `~/.local/bin/uv` donde la guía pone `uv`.

Si tampoco funciona, para y avisa a Claude con el texto exacto del error.

### 5. Iniciar sesión en Biwenger

Dónde: Cloud Shell, dentro de la carpeta `biwenger-mcp`. Si en el paso 4 tuviste que usar la ruta completa, escribe `~/.local/bin/uv` en lugar de `uv`. El fichero se guarda en tu carpeta personal, fuera del código, para que no se suba por error.

```
uv run biwenger-remote login --user marc --output ~/session.json
```

Pide tu correo y tu contraseña de Biwenger. La contraseña no se ve al escribirla, es normal. Si tienes varias ligas, te pide el número de la que quieres.

Debes ver: `Sesión de «marc» guardada en ... con permisos 600.` y una línea con la fecha de caducidad del token.

Apunta dos cosas:

- La fecha de hoy (el día del login).
- La fecha de caducidad que imprime. Si dice que no se puede saber cuándo caduca, apúntalo también.

### 6. Guardar la sesión como secreto

Dónde: Cloud Shell.

```
gcloud secrets create biwenger-session-marc --data-file=$HOME/session.json --replication-policy=automatic
```

Debes ver: `Created secret [biwenger-session-marc].` y `Created version [1] of the secret [biwenger-session-marc].`

Si este comando falla, borra el fichero antes de parar y de avisar a Claude. Contiene tu token y Cloud Shell guarda tu carpeta personal entre sesiones:

```
rm ~/session.json
```

### 7. Borrar el fichero de sesión

Dónde: Cloud Shell. Ya está guardada en el secreto, así que el fichero sobra.

```
rm ~/session.json
```

Debes ver: no imprime nada. Para comprobarlo:

```
ls ~/session.json
```

Debes ver: `No such file or directory`.

### 8. Dar acceso al secreto a la cuenta del job

El job se ejecuta con una cuenta de servicio. Hay que dejarle leer el secreto. Usaremos la cuenta que Google crea por defecto en el proyecto, y la indicaremos de forma explícita al desplegar.

Dónde: Cloud Shell. Primero necesitas el número del proyecto:

```
gcloud projects describe PROJECT_ID
```

Debes ver: una lista con varias líneas. Busca `projectNumber:` y apunta el número (solo cifras).

La cuenta por defecto se llama `PROJECT_NUMBER-compute@developer.gserviceaccount.com`. Ese formato de nombre no sale en la documentación que he podido leer (sin verificar). Si el comando siguiente dice que la cuenta no existe, para y avisa.

```
gcloud secrets add-iam-policy-binding biwenger-session-marc --member=serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com --role=roles/secretmanager.secretAccessor
```

Debes ver: `Updated IAM policy for secret [biwenger-session-marc].`

Para construir la imagen desde el código, esa misma cuenta necesita el rol Cloud Run Builder. El rol sí aparece en la documentación de Cloud Run. El comando exacto de abajo no lo he comprobado en la referencia de `gcloud` (sin verificar):

```
gcloud projects add-iam-policy-binding PROJECT_ID --member=serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com --role=roles/run.builder
```

Debes ver: una lista de roles que termina con `Updated IAM policy for project [PROJECT_ID].` Puede tardar unos minutos en aplicarse.

### 9. Desplegar el job de la sonda

Dónde: Cloud Shell, dentro de la carpeta `biwenger-mcp`. Construye la imagen desde el código y crea el job `biwenger-probe` en `europe-southwest1`. La variable `BIWENGER_SESSION_JSON` se rellena con el secreto. No hay reintentos (`--max-retries=0`): si Biwenger no responde, queremos verlo.

```
gcloud run jobs deploy biwenger-probe --source=. --region=europe-southwest1 --service-account=PROJECT_NUMBER-compute@developer.gserviceaccount.com --set-secrets=BIWENGER_SESSION_JSON=biwenger-session-marc:latest --command=biwenger-remote --args=probe --tasks=1 --max-retries=0
```

Debes ver: durante unos minutos, mensajes de construcción (`Building using Dockerfile...`). Al final, `Job [biwenger-probe] has successfully been deployed.`

Si pregunta si quiere crear un repositorio de Artifact Registry, responde `y`.

Sobre `--source` en jobs: el flag existe en la referencia de `gcloud run jobs deploy`. Que use el `Dockerfile` de la carpeta está documentado para servicios, no para jobs (sin verificar). Si el build falla o ignora el Dockerfile, para y avisa.

### 10. Ejecutar el job

Dónde: Cloud Shell. Espera a que termine.

```
gcloud run jobs execute biwenger-probe --region=europe-southwest1 --wait
```

Debes ver: `Execution [...] has successfully completed.` o un fallo. Las dos cosas son información útil. El fallo con código 1 es lo esperado si la sonda detecta un bloqueo.

### 11. Leer la salida

Dónde: Cloud Shell. Los logs pueden tardar unos segundos en aparecer. Si salen vacíos, espera y repite.

```
gcloud run jobs logs read biwenger-probe --region=europe-southwest1 --limit=20
```

Debes ver: una línea JSON.

## Cómo interpretar el resultado

Pasa si la línea es así (la fecha de `checked_at` será la de la ejecución):

```
{"public": "ok", "private": "ok", "checked_at": "2026-12-11T13:00:00+00:00", "token_expires_at": null}
```

`token_expires_at` puede traer una fecha en lugar de `null`. Eso no cambia el resultado.

Cualquier otra cosa significa que no pasa. Por ejemplo `"public": "access_denied"`, `"private": "access_denied"`, `"network_error"` o `"upstream_unavailable"`. Si la línea no sale o el job falla antes, tampoco pasa.

Qué hacer si no pasa:

- Para ahí.
- Si el fichero `~/session.json` sigue existiendo, bórralo con `rm ~/session.json`. Contiene tu token.
- Copia la línea JSON y cuéntasela a Claude. No contiene tu token ni tu contraseña.
- No pruebes rodeos: ni proxies, ni cambiar de IP, ni imitar la app oficial de Biwenger. Si Biwenger bloquea, el proyecto se detiene.
