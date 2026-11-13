# Contrato HTTP del asistente de plazas de S4

Juan Josué preparó J1 para revisión con Henry, Williams y Elio. La propuesta
se contrastó con el servicio del PR #34 y el cliente del PR #33. OpenAPI
marca la operación como planificada hasta que J2 integre la ruta y sus pruebas.
[Diseño S4](../../openspec/changes/sprint-04-asistente-plazas-sql/design.md) ·
[OpenAPI y ejemplos sintéticos](openapi.yaml)

`POST /api/v1/asistente/plazas` recibe un objeto JSON con un único campo
`consulta` de tipo string. Se recortan los espacios exteriores y se validan
de 1 a 500 puntos de código Unicode. Se conservan los espacios internos, la
puntuación y los valores literales de UGEL e ID. Campos adicionales, tipos
incorrectos y parámetros de URL devuelven 422 antes de acceder a SQL.

| Estado HTTP | Código o estado | Cuerpo y comportamiento |
|---|---|---|
| 200 | `resultado` | `consulta`, `estado`, `operacion`, `origen: SQL` y `datos` según la operación. |
| 200 | `no_soportada` | `consulta` y `estado`. El servicio no invoca la herramienta SQL. |
| 404 | `NO_ENCONTRADO` | Plaza privada o inexistente, con código y mensaje idénticos. |
| 422 | `ENTRADA_INVALIDA` | Solicitud inválida. |
| 500 | `ERROR_INTERNO` | Fallo inesperado con mensaje genérico. |
| 503 | `HERRAMIENTA_DESHABILITADA` | Control operativo deshabilitado. |
| 503 | `SERVICIO_NO_DISPONIBLE` | PostgreSQL no disponible. |
| 504 | `TIEMPO_AGOTADO` | Tiempo de la consulta SQL agotado. |

El 200 devuelve la consulta con el recorte exterior aplicado. `catalogos`
usa `Catalogos`, `listar` usa `ListadoPlazas` y `detalle` usa `Plaza`.
El listado sin coincidencias conserva el filtro y devuelve `total: 0` y
`plazas: []`. El detalle puede devolver una plaza pública vencida con su
estado y URL de fuente. La pantalla usa el estado para distinguir el vacío
SQL de una consulta fuera de alcance.

Los fallos reutilizan `Error` con `codigo`, `mensaje` e `id_solicitud`.
J2 usa el identificador HTTP que coincide con `X-Request-ID` y traduce los
códigos de la herramienta al estado de la tabla. Los errores operativos
conservan mensajes controlados. El cliente puede reintentar 503 o 504 de
forma explícita con la consulta original.

J2 compondrá `ServicioAsistentePlazas` con la herramienta SQL v1 y el pool
del backend. `ASISTENTE_SQL_HABILITADO` conserva el valor `false` por defecto.
La ruta permitirá `POST` para los orígenes CORS configurados. La herramienta
realiza una operación por consulta admitida y devuelve datos públicos de SQL.
[Contrato interno SQL](asistente-sql-interface.md) ·
[Servicio de Henry](https://github.com/WillimasRusbelths/WILLAKUY/pull/34) ·
[Cliente de Williams](https://github.com/WillimasRusbelths/WILLAKUY/pull/33)

La revisión de J1 incluye los ejemplos de éxito, vacío, fuera de alcance y
errores de OpenAPI. Los datos de ejemplo provienen de las fixtures sintéticas
de plazas. J2 retirará `x-estado: planificada` al publicar la operación y
verificará la integración con PostgreSQL real.
