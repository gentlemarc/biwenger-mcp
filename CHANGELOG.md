# Registro de cambios

Todos los cambios relevantes de Biwenger MCP se documentan en este archivo. El formato está
basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto permanece en
beta.

## [Sin publicar]

### Añadido

- Base tipada de Agent Advisor V2, con estrategias versionadas, presupuestos normativos, evidencia
  trazable e informes de solo lectura.
- Arquitectura host-native para utilizar el modelo del host MCP sin exigir una clave adicional de
  API al proyecto.
- CI separado para el MCP actual y el paquete `advisor`.

### Cambiado

- Documentación consolidada en fuentes canónicas de arquitectura, privacidad, pruebas y cambios.

## [0.3.0] - 2026-09-02

### Añadido

- Aviso visible de que el proyecto no es oficial y de que sus capacidades son exclusivamente de
  lectura.
- Enlace a la ayuda oficial para cuentas creadas con Google, Apple o Facebook, sin mostrar botones
  sociales no funcionales.

### Cambiado

- Rediseño completo del asistente local de conexión, con identidad propia inspirada en el entorno
  deportivo y sin copiar composición, logotipos ni recursos de Biwenger.
- Lenguaje neutral para cualquier ordenador y para el almacenamiento seguro del sistema.
- Estados diferenciados para acceso, selección de liga, conexión completada y desconexión.
- Instrucciones claras para reiniciar Claude Desktop después de cambiar la sesión.

### Seguridad

- HTML, CSS y JavaScript autocontenidos, sin fuentes, imágenes ni scripts remotos.
- Se mantienen la escucha en loopback, el nonce, la caducidad, los límites de entrada, la CSP y la
  ausencia de registros de credenciales.

## [0.2.2] - 2026-09-02

### Añadido

- Compatibilidad con ligas de LaLiga Clásica que usan cualquiera de los siete sistemas de
  puntuación predefinidos: Diario AS, SofaScore, Estadísticas, Feeberse Score, Media AS y
  SofaScore, Media AS y Feeberse o Biwenger Social.

### Corregido

- Descubrimiento de ligas adaptado a la estructura real de Biwenger: una liga normal usa
  `mode: league` y `type: normal`, mientras fichajes Clásica se identifica mediante
  `marketMode: classic`.

### Verificado

- Instalación del MCPB, inicio de sesión, descubrimiento de tres ligas, selección de una liga
  SofaScore y consultas privadas mediante Claude Desktop en macOS.

### Limitaciones

- Las puntuaciones personalizadas siguen pendientes de validación.

## [0.2.1] - 2026-09-02

### Corregido

- El asistente acepta el formato actual de `/api/v2/auth/login`, que devuelve `token` en la raíz.
- Se mantiene compatibilidad con el formato histórico `data.token`.

### Seguridad

- El token continúa guardándose únicamente en el llavero de macOS.
- La contraseña se descarta después del intento de acceso y no se registra.

## [0.2.0] - 2026-09-01

### Añadido

- Primera extensión MCPB para macOS, preparada para pruebas antes de abrir el repositorio al
  público.
- Instalación en Claude Desktop mediante `.mcpb` con el runtime `uv` administrado por el host.
- Conexión desde un navegador local mediante correo y contraseña propia de Biwenger.
- Descubrimiento y selección de ligas, verificación mediante `/home` y almacenamiento de la sesión
  en el llavero de macOS.
- Compatibilidad con siete sistemas de puntuación estándar de LaLiga Clásica.
- Herramientas locales de conexión y desconexión; las nueve consultas deportivas quedan
  disponibles cuando su diagnóstico es correcto.
- Política de privacidad, modelo de amenazas, arquitectura, paquete instalable y suma SHA-256.

### Limitaciones

- Compatibilidad limitada a macOS, LaLiga y fichajes Clásica.
- Proyecto no oficial basado en endpoints que Biwenger puede cambiar.
- La copia `-dev-signed.mcpb` usa una firma autocreada y no es instalable en la versión de Claude
  Desktop comprobada; el `.mcpb` principal es un ZIP estricto sin ese bloque anexo.
- En esta versión, la autenticación real por contraseña y una instalación limpia todavía debían
  completarse manualmente antes de declararla estable.
- El análisis de rivales quedaba pospuesto para una entrega posterior.
