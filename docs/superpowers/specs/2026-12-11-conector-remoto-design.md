# Conector remoto de Biwenger MCP: diseño

- Creado: 2026-12-11
- Estado: aprobado por Marc el 2026-12-11
- Rama de trabajo: `remote-connector`
- Plan: `docs/superpowers/plans/2026-12-11-conector-remoto.md`
- Sustituye a: nada. El modo local (stdio y `.mcpb`) sigue igual.

## 1. Qué se quiere y por qué

Marc quiere consultar su liga de Biwenger con Claude desde el móvil y desde
el navegador, sin que tenga que haber un ordenador suyo encendido con la
extensión local. Para eso el MCP tiene que vivir en un servidor y añadirse
a Claude como conector personalizado por URL.

Es para un solo usuario: Marc, con su cuenta y su liga. A futuro le gustaría
abrirlo a quien lo quiera, pero eso no entra en esta versión (ver sección 8).

## 2. Objetivos

1. Las nueve herramientas de consulta actuales funcionan desde Claude en
   web y en la app del móvil, a través de un conector personalizado.
2. El servicio corre en Google Cloud Run y cuesta 0 € o céntimos al mes
   con el uso de una persona.
3. Nadie sin el secreto de acceso puede usar el conector.
4. El modo local actual (stdio, `.mcpb`, llavero, asistente de conexión)
   no cambia de comportamiento y sus tests siguen pasando.

## 3. Lo que no se hace

- Login con Google u OAuth. Va en una versión posterior.
- Varios usuarios o varias cuentas de Biwenger funcionando. Sí se prepara
  la estructura (sección 8).
- Guardar la contraseña de Biwenger en el servidor o renovar el token solo.
- Herramientas de escritura (pujar, vender, alinear). Sigue siendo solo lectura.
- Rehacer el asistente de conexión para que funcione en remoto.

## 4. Lo que lo convertiría en un fracaso aunque funcione

- Que el token de Biwenger o el secreto de acceso aparezcan en registros,
  en respuestas de herramientas, en el repo o en la imagen del contenedor.
- Que el servicio responda a herramientas sin comprobar el secreto.
- Que se rompa la instalación local que ya funciona.
- Que para saltarse un bloqueo de Biwenger se añadan proxies, rotación de
  IP o cabeceras que imiten a la app oficial. Si Biwenger no deja, se para.

## 5. Restricciones

- Cloud Run solo sirve MCP por HTTP (streamable HTTP), no por stdio.
- El servicio escala a cero. No puede depender de memoria entre peticiones:
  ni sesiones MCP con estado ni la caché como algo necesario.
- Claude no puede identificarse con IAM de Google, así que el servicio se
  despliega admitiendo peticiones sin autenticar de Google y la cerradura
  va dentro de la aplicación.
- La autenticación por cabecera fija de los conectores personalizados de
  Claude está en beta y puede no estar disponible en la cuenta de Marc.
- La autenticación de un conector no se edita: se borra y se vuelve a añadir.
- La API de Biwenger no es pública ni estable. No se sabe si responde a
  IPs de Google Cloud.
- Marc no tiene todavía equipo personal. El código se escribe en la sesión
  en la nube de Claude y se sube a GitHub, en la rama `remote-connector`.
- Los pasos que necesitan la cuenta de Google de Marc o su contraseña de
  Biwenger (paso cero, login, despliegue) se lanzan en Google Cloud Shell,
  que es una terminal de Google que se abre en el navegador. Nada se
  instala ni se ejecuta en el portátil de empresa. Claude no ve ni teclea
  esas credenciales.
- En Cloud Shell no hay llavero ni navegador local, así que ni el asistente
  de conexión ni el almacenamiento seguro actuales sirven allí.
- Dependencias actuales: Python 3.11+, `mcp==2.1.1`, `httpx`, `pydantic`, `uv`.

## 6. Caminos considerados

### Dónde se aloja

| Opción | Coste | Por qué sí o no |
|---|---|---|
| Cloud Run | 0 € con la capa gratuita | **Elegida por Marc.** Gratis a este uso y ya conoce GCP |
| Fly.io | 1 a 2 $ al mes | Válida, pero de pago y plataforma nueva |
| Railway | 5 $ al mes mínimo | Más cara sin dar nada a cambio |
| VPS | 5 a 6 € al mes | Mantenimiento propio, desproporcionado |

### Cómo se cierra el acceso

| Opción | Trabajo | Por qué sí o no |
|---|---|---|
| A. Clave fija en cabecera | Muy poco | **Preferida** si la cuenta de Marc tiene la beta |
| B. Secreto dentro de la URL | Muy poco | **Alternativa** si no hay A. Funciona en cualquier plan |
| C. Login con Google (OAuth) | Duplica el proyecto | Aplazada: para un usuario la ventaja es pequeña |

Marc aprobó A, con B de reserva. C queda para después.

### Dónde vive el token de Biwenger

Una sola opción razonable: la sesión como secreto en Secret Manager, que
Cloud Run entrega al servicio. Se descartó guardar la contraseña en el
servidor para renovar solo.

## 7. Diseño

### 7.1 Paso cero: comprobar que Biwenger responde desde Cloud Run

Antes de escribir nada del resto. Un contenedor mínimo en Cloud Run, en la
región de Madrid (`europe-southwest1`), que haga:

1. un GET al catálogo público (`cf.biwenger.com`), y
2. un GET autenticado (`/api/v2/home` en `biwenger.as.com`) con la sesión real.

Si alguno devuelve 403 o no responde de forma repetida, el proyecto se
detiene y se le dice a Marc. No se busca rodeo. Es un experimento de usar
y tirar: no lleva tests ni se conserva.

Esta prueba también responde a si el token sirve desde otra IP distinta de
la que hizo el login.

Es una puerta dura. Lo lanza Marc desde Cloud Shell, porque hace falta su
proyecto de Google Cloud y su sesión. Necesita antes el login por terminal
de 7.4, que es por tanto lo primero que se construye. El código del resto (7.2 en
adelante) se puede escribir y probar en local sin Cloud Run, pero no se
despliega ni se da por bueno hasta que Marc confirme que el paso cero pasa.
Si no pasa, el plan termina ahí.

### 7.2 Entrada HTTP

Un punto de entrada nuevo junto al de stdio, que reutiliza `build_server`
y sirve las mismas herramientas por streamable HTTP, sin estado, en el
puerto que indique `PORT`. La forma exacta con `mcp==2.1.1` la decide quien
lo construya tras mirar el SDK.

En este modo no se registran `connect_biwenger` ni `disconnect_biwenger`:
abren un navegador local que en el servidor no existe. Cuando la sesión
caduca, el error dice que hay que renovar el token en el servidor, no que
se use `connect_biwenger`.

### 7.3 Cerradura

Una pieza aislada que recibe la petición y decide si pasa. Todo lo demás
no sabe cómo se comprueba. Es el único sitio que habrá que cambiar cuando
llegue el login con Google.

- El secreto llega por variable de entorno desde Secret Manager.
- Si el secreto falta o es corto (menos de 32 caracteres), el servicio no
  arranca. Nunca queda abierto por un fallo de configuración.
- La comparación es en tiempo constante.
- Modo A: se comprueba una cabecera (`x-api-key`).
- Modo B: se comprueba un tramo de la ruta (`/k/<secreto>/mcp`).
- Se construyen los dos modos y se elige por configuración. Una petición
  sin secreto válido recibe un rechazo sin detalles.
- En modo B el secreto acaba en los registros de peticiones de Cloud Run,
  dentro del proyecto de Marc. Es un coste conocido y aceptado de B, y debe
  quedar escrito en el modelo de amenazas.

### 7.4 Sesión de Biwenger

- Hoy el login solo existe como asistente en un navegador local que guarda
  el token en el llavero. Eso no funciona en Cloud Shell.
- Se añade un comando de login por terminal. Pide el correo y la contraseña
  de Biwenger con entrada oculta, reutiliza la autenticación que ya existe
  (`AuthenticationClient`: entrar, listar ligas compatibles, verificar),
  deja elegir liga y escribe el JSON de sesión (token, liga, usuario,
  puntuación) en la ruta que se le indique, con permisos 600.
- La contraseña no se guarda, no se registra y no se acepta como argumento
  ni como variable de entorno: solo por teclado.
- Solo existe en la línea de comandos, no como herramienta MCP.
- Marc lo lanza en Cloud Shell, sube el fichero como secreto y lo borra.
- Por qué no el menú web que ya existe: ese asistente solo escucha en
  `127.0.0.1` de la máquina que lo ejecuta y guarda en el llavero. En Cloud
  Shell no hay llavero y la página no pasa sus propias comprobaciones de
  origen. Adaptarlo para servirlo desde el servidor es justo la pieza de
  login para otros usuarios, que va en la versión siguiente (sección 8).
  En esta versión el login por terminal es solo para Marc como operador.
- La lógica de login sigue separada de cómo se pide (`AuthenticationClient`
  no sabe si lo llama el menú web o la terminal), para que el menú web
  pueda reutilizarse en remoto más adelante.
- Cloud Run entrega ese secreto al servicio en una variable de entorno
  (`BIWENGER_SESSION_JSON`). Se descartó montarlo como fichero y reutilizar
  `BIWENGER_CONFIG`: el lector actual rechaza enlaces simbólicos y exige
  permisos 600, y un secreto montado no garantiza ninguna de las dos cosas.
  El lector de ficheros del modo local no se relaja.
- Renovar: repetir el login por terminal en Cloud Shell y subir una versión
  nueva del secreto.
- El token no es eterno: Biwenger lo caduca cuando quiere y entonces hay
  que repetir el login. Lo que no se sabe es cada cuánto.
- Para averiguarlo, el login por terminal mira si el token trae dentro su
  fecha de caducidad (si es un JWT la trae) y la enseña. Se lee en local,
  sin enviar el token a ningún sitio. Si el token es opaco, lo dice.
- El fichero de sesión guarda la fecha del login y, si se conoce, la de
  caducidad. `get_context` las devuelve en modo remoto, para que Marc vea
  cuánto le queda o cuánto lleva durando.
- Si resulta que caduca cada pocos días, se replantea con Marc.

### 7.5 Arranque

Hoy el servidor ejecuta un diagnóstico al arrancar y registra solo las
herramientas verificadas. En Cloud Run cada arranque en frío lo repetiría.
Quien lo construya mide cuánto tarda y decide si se mantiene, se acorta o
se hace en la primera petición. Lo que no se pierde es la regla: no se
ofrece una herramienta cuyo contrato no se ha verificado.

### 7.6 Despliegue

- `Dockerfile` con `uv`, usuario sin privilegios, sin secretos en la imagen.
- Cloud Run en `europe-southwest1`, mínimo 0 instancias, máximo 1.
- Dos secretos en Secret Manager: la sesión de Biwenger y la clave de acceso.
- Una guía `docs/DEPLOY_CLOUD_RUN.md` con los comandos, uno por línea y
  diciendo dónde se lanza cada uno.
- Despliega Marc desde Cloud Shell, clonando la rama de GitHub.

### 7.7 Registros

No se registran cuerpos, cabeceras de autenticación ni el token. Igual que
hoy en local.

### 7.8 Tests

- Cerradura: sin secreto, secreto malo, secreto bueno, en los dos modos.
- Arranque sin secreto configurado: falla.
- Modo remoto: no aparecen las herramientas de conexión y desconexión.
- Modo local: la batería actual pasa sin cambios.
- Almacén de sesiones: usuario conocido devuelve su sesión, desconocido no.
- Dos usuarios de prueba no comparten cliente ni caché.
- Login por terminal: la contraseña no aparece en salida, registros ni
  fichero; se detecta caducidad en un JWT de prueba y se informa si es opaco.

### 7.9 Cuándo está terminado

No basta con que pasen los tests. Está terminado cuando Marc añade el
conector en Claude y `get_context` devuelve su liga desde el navegador y
desde la app del móvil. Esa comprobación la hace Marc. En ese momento se ve
también si su cuenta ofrece cabeceras de petición (modo A) o hay que usar B.

### 7.10 Documentación

`THREAT_MODEL.md`, `PRIVACY.md` y `ARCHITECTURE.md` afirman hoy que no hay
servidor remoto. Se actualizan para describir los dos modos y los riesgos
nuevos: token en un servidor, URL pública, secreto de acceso.

## 8. Terreno preparado para varios usuarios

Marc quiere acercarse todo lo posible a que lo use quien quiera. Esta
versión sigue siendo de un solo usuario, pero se construye con la forma de
una de varios. Lo que sí se hace ahora:

1. **La cerradura devuelve quién es, no solo si pasa.** Hoy siempre
   devuelve el mismo identificador de usuario (el de Marc). Con login de
   Google devolverá el de cada persona.
2. **La sesión de Biwenger se busca por usuario.** Una pieza "almacén de
   sesiones" con una operación: dame la sesión de este usuario. Hoy tiene
   una sola implementación, que lee el fichero montado y solo conoce a un
   usuario. Mañana se cambia por una que lea de donde toque.
3. **Un cliente de Biwenger por usuario, no uno global.** Hoy el servidor
   crea un único cliente al arrancar. En modo remoto se crea al llegar la
   petición, según quién sea, y se guarda en un registro por usuario. Así
   la caché y el diagnóstico de herramientas quedan separados por persona
   sin trabajo extra.
4. **Nada en el modo remoto da por hecho que solo hay una cuenta:** ni
   variables globales con la sesión, ni mensajes de error, ni nombres de
   secretos (el secreto de sesión lleva el identificador de usuario).
5. **Login separado de su interfaz** (ver 7.4).

Lo que no se hace ahora, y por qué:

- **Login con Google.** Se cambia la cerradura (7.3) y se vuelve a añadir
  el conector. Con los puntos 1 a 4 hechos, nada más debería moverse.
- **Menú web de login servido por el servidor**, para que otra persona
  conecte su Biwenger sin terminal. Cambia el modelo de amenazas: la
  contraseña de otra gente cruzaría internet hasta el servidor de Marc.
- **Almacén real de sesiones de terceros** (base de datos, cifrado por
  usuario, borrado de cuenta).
- **Revisar las condiciones de uso de Biwenger** antes de abrirlo a otros.
  No es código, pero es lo que de verdad bloquea el multiusuario.

Estas cuatro dependen de decisiones que aún no están tomadas. Construirlas
ahora sería adivinar. Para compartirlo hoy sin custodiar nada, cada persona
puede instalar el `.mcpb` local.

## 9. Lo que decide quien lo construya

- La API concreta del SDK para servir por HTTP.
- Nombres de módulos, variables de entorno y comando de arranque.
- Qué hacer con el diagnóstico de arranque (7.5), midiendo.
- Estructura exacta del `Dockerfile`.
- Si la caché de 60 segundos se deja o se quita en remoto.

## 10. Decisiones tomadas por Claude, no por Marc

Marc no las ha discutido una a una. Que las revise al leer.

- Token en Secret Manager con renovación manual.
- Región de Madrid.
- Máximo de una instancia.
- Desactivar conexión y desconexión en remoto.
- El servicio no arranca sin secreto de acceso.
- Parar si Biwenger bloquea, sin buscar rodeos.
- Preparar el terreno multiusuario solo con las cinco piezas de la sección
  8 (pedido por Marc; el alcance concreto lo propone Claude).
- Añadir un login por terminal que escribe la sesión en un fichero (7.4).
- Usar Cloud Shell para todo lo que necesite credenciales de Marc.
- Medir la duración del token leyendo su caducidad si la trae (pedido por
  Marc) y enseñarla en `get_context`.
- Login por terminal en esta versión; el menú web en remoto, en la siguiente.
- El paso cero es una puerta dura que lanza Marc (7.1).
- Construir los dos modos de cerradura, A y B.
- Terminado significa conexión real desde web y móvil, no solo tests (7.9).
