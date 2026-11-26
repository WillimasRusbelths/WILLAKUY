# Contrato documental del piloto en la nube

Tarea 1.1 de Juan Josué. En el chat del 25 de noviembre de 2026, Juanjo
comunicó la conformidad de Henry (OCR y generación), Williams (Flutter)
y Jhonathan (operación) con el contrato publicado en el
[PR #61](https://github.com/WillimasRusbelths/WILLAKUY/pull/61).
Véanse el [diseño del cambio](../../openspec/changes/piloto-nube-documentos-escaneados/design.md)
y el [OpenAPI vigente](openapi.yaml).

## Proveedor de recuperación

FastAPI mantiene la selección de fábrica del servidor y el ciclo de vida
definido en el [contrato RAG](rag-interface.md). El perfil de nube selecciona
una fábrica SQL del paquete `willakuy_rag`. La fábrica entrega el mismo
`Retriever`, con `preparar()`, `comprobar_disponibilidad()` y
`buscar(consulta, limite=5)` asíncronos. Los clientes siguen usando la misma API.

- `preparar()` comprueba el acceso al esquema de búsqueda y deja el proveedor
  listo para servir. `comprobar_disponibilidad()` comprueba nuevamente el acceso
  a PostgreSQL y a las tablas de recuperación. El corpus vacío es válido.
  Ambos métodos quedan independientes de las cuotas de OCR y generación.
- La búsqueda respeta el corpus configurado, las versiones activas y las
  páginas revisadas. Prioriza número de publicación exacto y luego ordena
  coincidencias por texto en español, con desempate estable por documento y
  posición del pasaje. Devuelve como máximo `limite` resultados.
- Cada resultado mantiene `documento_id`, `titulo`, `version` (SHA-256 del
  PDF original), `pagina` (entero desde uno), `texto`, `fuente_url` y
  `puntuacion` (número finito usado para ordenar coincidencias). El significado
  de la puntuación depende del proveedor. La cita conserva la URL del original
  y la página por separado.
- La entrada inválida genera `ValueError`. El fallo de almacenamiento o del
  esquema genera `RagUnavailableError`. Una búsqueda válida sin coincidencias
  devuelve una lista vacía.

## Entrada y salida del adaptador OCR

Contrato interno entre la ingesta y el adaptador que construye Henry. El
[esquema JSON](piloto-nube-ocr.schema.json) documenta la representación
normalizada para las pruebas del adaptador. La integración es una llamada
interna y no incorpora una ruta pública.

| Límite | Contrato propuesto |
|---|---|
| Entrada del adaptador | `extraer_paginas(pdf: bytes)` asíncrono. Recibe el PDF autorizado, validado y acotado por la ingesta. El llamador conserva el corpus, la identidad estable, el SHA-256 y la URL de procedencia. |
| Salida utilizable | Una secuencia ordenada de páginas con `pagina: int` desde uno, `texto: str` y `requiere_revision: bool`. Si el proveedor enumera desde cero, el adaptador convierte una vez. Cada número del PDF aparece una sola vez. |
| Página sin texto o dudosa | Conserva su número original. Una página sin texto reconocible devuelve texto vacío y requiere revisión. El operador revisa el texto y contrasta fechas, identificadores y tablas críticos con el PDF antes de habilitarlos para búsqueda. |
| Salida inválida o incompleta | Falla el intento completo si faltan páginas esperadas, hay páginas duplicadas o la respuesta no se puede interpretar. La ingesta contrasta la secuencia con el número de páginas del PDF. |
| Fallos recuperables | Distinguir `cuota_agotada`, `tiempo_agotado`, `proveedor_no_disponible` y `respuesta_invalida` mediante un código interno estable. Registrar solo el código de fallo. Un timeout queda pendiente de decisión del operador. |

El adaptador entrega el texto extraído como contenido literal. La ingesta
compara los números devueltos con la secuencia `1..N` del PDF, incluyendo las
páginas vacías. Esta comprobación depende del PDF y se realiza al integrar el
adaptador. Los errores se comunican como excepciones internas con un atributo
`codigo`, con los valores de la tabla. El operador puede distinguir cuota
agotada, timeout y respuesta inválida sin inspeccionar el mensaje del proveedor.

La ingesta reserva primero la combinación de corpus, documento y hash.
Un reintento de una versión ya extraída reutiliza el texto persistido. Los
resultados se registran para revisión y la activación posterior conserva la
versión previa hasta confirmar la publicación de la nueva.

## Compatibilidad para los clientes

| Ruta / condición | Contrato público |
|---|---|
| `GET /api/v1/documentos/disponibilidad` | 200 con `estado: disponible` cuando la recuperación SQL está operativa. 503 `SERVICIO_NO_DISPONIBLE` si está en preparación o falla. |
| `GET /api/v1/documentos/buscar?q=...` | 200 con `consulta` y `resultados`, inclusive lista vacía. `q` es obligatorio y `limite` acepta de 1 a 5. 422 para entrada inválida y 503 para recuperación no disponible. |
| `POST /api/v1/documentos/responder` | Conserva el [contrato de respuesta](respuesta-documental-interface.md). 200 `respondida` con afirmaciones y citas verificables o 200 `sin_evidencia` con ambas listas vacías. 422 para entrada inválida. |
| Concurrencia local de generación | 429 `GENERACION_OCUPADA` con fuentes vacías. |
| Proveedor de generación sin cupo o no disponible | 503 `GENERACION_NO_DISPONIBLE`. Si se obtuvieron fuentes verificadas, se devuelven como evidencia recuperada. |
| Plazo de generación agotado | 504 `GENERACION_AGOTADA` y las fuentes verificadas que ya se hayan recuperado. |

La búsqueda y el POST conservan la política de normalización de entrada de cada
ruta. Las citas del POST mantienen `cita_id` con los metadatos de la evidencia
recuperada y excluyen `puntuacion`. Flutter puede mostrar los fragmentos de un
error técnico y conservar la consulta para reintentar. Las rutas de plazas
conservan su contrato y su fuente SQL.

## Comprobación

`test_contrato_ocr_piloto.py` valida la representación normalizada con casos
sintéticos. `test_respuestas_http.py` comprueba la correspondencia entre disponibilidad,
búsqueda, respuesta con cita, abstención y fallo de generación usando un
proveedor controlado de pruebas. `test_postgres.py` comprueba migraciones,
publicación y búsqueda con PostgreSQL 16 y un adaptador OCR de prueba. El
ensayo con Mistral se incorpora al integrar la tarea 1.4.

## Activación del perfil SQL

Aplicar Alembic hasta `0003_documentos_sql` o una revisión posterior y
configurar en el backend:

```dotenv
WILLAKUY_RAG_FACTORY=willakuy_rag.recuperacion_sql:crear_retriever
RAG_CORPUS=piloto
```

Usar el `DATABASE_URL` habitual. Este perfil prepara PostgreSQL sin
`RAG_MODEL_MANIFEST`. La búsqueda textual usa el diccionario español y
admite consultar el número de publicación completo. Los datos vectoriales
anteriores se conservan en sus tablas. Para aparecer en el perfil nuevo,
cada versión debe incorporarse y publicarse con sus páginas aprobadas.

La operación interna entrega el PDF a `incorporar` con el adaptador
`extraer_paginas`. El operador activa una versión extraída con
`publicar(documento_id, version, paginas_revisadas)`. Los estados de fallo
permiten un reintento explícito con `reintentar=True`. Una reserva aún marcada
como `pendiente_ocr` devuelve su estado y evita otra llamada, incluso tras una
interrupción del proceso con resultado incierto.
