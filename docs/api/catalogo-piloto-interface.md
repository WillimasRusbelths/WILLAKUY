# Contrato del catálogo de publicaciones

Propuesta de Juanjo para coordinar la tarea 2.1 con Williams, según el
[diseño del piloto](../../openspec/changes/piloto-nube-documentos-escaneados/design.md).
El [borrador OpenAPI](catalogo-piloto.openapi.yaml) define las rutas y cuerpos que
puede usar el futuro adaptador HTTP de [Explorar](https://github.com/WillimasRusbelths/WILLAKUY/pull/67).

## Operaciones y filtros

| Operación de Flutter | Solicitud propuesta |
| --- | --- |
| `opciones()` | `GET /api/v1/publicaciones/opciones` devuelve `tipos`, `anios` y `ugels`. |
| `listar(filtro)` | `GET /api/v1/publicaciones` acepta `q`, `tipo`, `anio`, `ugel` y `pagina`, todos opcionales. |
| `detalle(publicacionId)` | `GET /api/v1/publicaciones/{publicacion_id}` devuelve la ficha vigente de la publicación. |
| `desdeDocumento(documentoId, version)` | `GET /api/v1/publicaciones/desde-documento` con ambos valores como parámetros de consulta. |

El listado combina filtros mediante AND. La búsqueda compara texto y número
de publicación. Las etiquetas de `tipo` y `ugel` se envían tal como devuelve
`opciones`. El año se aplica a `fecha_publicacion`. Las opciones se calculan
sobre el catálogo público del corpus activo, con valores únicos, años en
orden descendente y etiquetas en orden alfabético. Una publicación de
alcance general usa `ugel: null` y queda disponible si no se filtra por UGEL.

La paginación empieza en 1 y entrega hasta 20 publicaciones por página.
`tamano` vale 20 y `total` cuenta las coincidencias de todos los filtros
antes de paginar. El orden es fecha descendente y luego identificador
ascendente. Una consulta válida sin coincidencias o fuera de rango devuelve
HTTP 200 con `items: []`, la página solicitada y el total correspondiente.
El cliente omite `q` cuando el campo está vacío. La API rechaza valores
inválidos o parámetros repetidos con HTTP 422.

## Identidad, versiones y relaciones

- `id` identifica la ficha durante todo su ciclo de vida. El `documento_id`
  identifica la evidencia recuperada y `version` es el SHA-256 del PDF.
  Los identificadores `opciones` y `desde-documento` se reservan para las rutas.
  La resolución consulta el par exacto de una cita pública. Si coincide con
  una versión histórica publicada, devuelve la ficha actual de esa publicación.
  La UI conserva el enlace original de la cita y puede comparar el hash recibido
  para señalar una nueva versión. Un par inexistente o nunca público devuelve 404.
- `fecha_publicacion` usa `YYYY-MM-DD`. Es la fecha de publicación registrada,
  con independencia de la vigencia del documento o de una plaza.
  `fuente_url` es la fuente de la versión actual de la ficha.
- `relacionadas` contiene resúmenes de publicaciones públicas con vínculos
  confirmados por el operador. Una convocatoria puede listar su fe de erratas
  y la ficha de la fe de erratas puede enlazar de vuelta a la convocatoria.
  Cada ficha conserva su fuente. Los resúmenes se entregan sin relaciones
  anidadas. La versión histórica de la cita conserva
  la procedencia registrada en la respuesta documental.
- HTTP 404 oculta la existencia de recursos privados. HTTP 503 indica fallo
  del almacenamiento para que la pantalla ofrezca reintentar. Ambos siguen
  el formato `Error` vigente con `id_solicitud` y `X-Request-ID`.

La rama de Juanjo incorpora estas rutas al [OpenAPI de la API](openapi.yaml).
Las pruebas comprueban que coincide con el borrador del PR y verifican ejemplos
sintéticos. Para consultar un catálogo concreto, el backend usa el mismo
`RAG_CORPUS` que la recuperación documental. El acuerdo con los consumidores
se registra antes de integrar la entrega.
