# Contrato de recuperación RAG — ciclo de vida S2

Extensión aditiva D1/D3 del diseño S2 para implementar módulos por separado.
Juan comunicó en el chat del 2026-10-25 que Henry, Williams y Jhonathan están
de acuerdo con los métodos y la ruta propuestos. Es conformidad comunicada por
Juan, no revisiones formales de GitHub ni aceptación funcional de S2.
OpenAPI define la interfaz HTTP; este archivo define la interfaz interna.

Henry entregará un paquete instalable `willakuy_rag` en `tecnologia/rag/`, con
`willakuy_rag.retrieval` como entrada pública. Se instala por dependencia local;
no copiar código RAG al backend ni modificar `sys.path`.

```python
# Interfaz objetivo: Henry implementa; Juan inyecta el proveedor en FastAPI.
class Retriever:
    async def preparar(self) -> None: ...
    async def comprobar_disponibilidad(self) -> None: ...
    async def buscar(self, consulta: str, limite: int = 5) -> list[dict]: ...

class RagUnavailableError(Exception): ...
```

Cada diccionario cumple el schema `Fragmento` de OpenAPI: `documento_id`, `titulo`,
`version` (SHA-256 del PDF), `pagina` desde 1, `texto`, `fuente_url` y `puntuacion`.
Resultados ordenados por similitud, máximo `limite`; corpus vacío devuelve `[]`.
La puntuación no es probabilidad de veracidad. Consulta no vacía y <=500 caracteres,
límite 1..5; validación inválida produce `ValueError`. Fallo de DB/modelo o
incompatibilidad de embeddings produce `RagUnavailableError`, sin resultados ficticios.
Juan traduce validación a 422 e indisponibilidad a 503 con el schema `Error`.

Juan prueba el adaptador con un doble **solo en tests** que implementa el ciclo completo;
Henry prueba extracción, chunks y búsqueda independientemente de FastAPI.
El backend de producción exige un proveedor real; no importa `tecnologia/infra/dev/` ni fixtures.
Elio prepara el evaluador contra esta misma interfaz y permite inyectar el proveedor.
Un resultado con un doble verifica el evaluador, no acredita recuperación RAG real.

## Preparación y disponibilidad S2

Henry implementa `preparar`: asíncrono, sin argumentos del usuario, idempotente y
concurrente por instancia. Produce un vector técnico E5 real con artefactos locales
verificados antes de terminar; sin corpus, DB ni descargas. Fallo:
`RagUnavailableError`, sin instancia parcialmente lista. CLI/evaluador conservan
la búsqueda diferida; la API exige preparación previa.

`comprobar_disponibilidad` comprueba DB/pgvector/tablas y firma mediante lectura
pública del motor; devuelve `None`, incluso con corpus vacío. No codifica consultas,
no carga pesos ni reingesta. Fallo: `RagUnavailableError`. El backend no accede a
`store`, `_load`, `_model` ni otros internos del paquete.

Juan integra una tarea por lifespan: fábrica/importación fuera del event loop,
`preparando` → `listo`/`fallido`, al cerrar `cerrando`. Ningún GET prepara o
reintenta la fábrica. El cierre espera la preparación antes de liberar el Engine;
un await cancelado no detiene un hilo de Torch. Una carga bloqueada puede requerir
la terminación acotada de proceso del runner operativo.

| HTTP | Respuesta |
|---|---|
| `GET /api/v1/documentos/disponibilidad` con modelo listo y almacenamiento compatible | 200 `{"estado":"disponible"}`; corpus vacío permitido |
| Disponibilidad preparando/fallida o almacenamiento inaccesible/incompatible | 503 `Error`, código `SERVICIO_NO_DISPONIBLE`, mensaje fijo e ID |
| Búsqueda válida durante preparación/fallo | 503 inmediato, sin esperar pesos ni datos parciales |
| Búsqueda inválida o parámetros repetidos, aun sin modelo listo | 422 `Error`, antes de obtener proveedor |
| Salud SQL y plazas con E5 preparando/fallido | Semántica SQL previa; no dependen de preparación documental |

La comprobación lee el almacenamiento en cada llamada. DB caída se recupera
recomprobando sin recargar E5; fallo del modelo requiere corrección y reinicio.
No cambia `Fragmento`, consulta/límite, rutas SQL, CORS ni configuración SQL interna.
Flutter conserva su timeout de 15 s y no necesita polling nuevo: operación espera
disponibilidad antes de la primera búsqueda del proceso.

Registro de validación histórica al 2026-10-27: backend construido sobre D1/D3 y probado en snapshot temporal
con H1 (`d78ff91`, PR #15) y H2 (`752a70c`, PR #16). La suite completa aprobó
264 pruebas y 45 subcasos con PostgreSQL 16/pgvector y E5 reales. H1/H2 ya se
fusionaron con autorización en `main` (`6eef414` y `b7d72e7`) y se incorporaron
a esta rama; la CI del PR #18 se repite sobre esa combinación. Un proveedor
S1 sin el ciclo completo responde 503 seguro; no se añade un adaptador ficticio.
Evidencia y alcance: `docs/00-gestion/entrega-juan-s2.md`.

Estado vigente: H1/H2 y backend integrados por #15/#16/#18. La aceptación de
#21 comprobó frío, reinicio, continuidad SQL con manifiesto inválido y recuperación
de DB sin recarga. [Cierre y evidencia S2](../00-gestion/cierre-s2.md).

## Persistencia y propiedad

Juan mantiene migraciones de plazas. Henry mantiene las tablas/documentos y las
migraciones RAG. Hay un único directorio Alembic en el backend; Henry propone sus
migraciones en archivos distintos después de acordar el esquema con Juan.
Mientras llega ese directorio puede diseñar SQL y probar el repositorio RAG en una
DB local de pruebas; la integración final aplica migraciones desde cero, sin crear
tablas automáticamente en producción. Coordinar IDs/down_revision antes del merge.

No es necesario esperar a tener plazas para extraer, fragmentar o generar embeddings.
No es necesario esperar a tener RAG para implementar plazas o el adaptador HTTP.
La comprobación de persistencia/recuperación real requiere PostgreSQL/pgvector;
Jonathan prepara la DB como entrega separada de Compose/API/Flutter.

## Datos compartidos

Fixtures en `tecnologia/rag/tests/fixtures/`: PDF sintético de tres páginas,
metadatos/hash, casos iniciales de evaluación y CSV de plazas. Dominio `example.org`,
instituciones y códigos de demostración: no representan fuentes ni convocatorias reales.
La fecha fija de referencia es `2030-01-15`; las pruebas fijan su reloj a esa fecha.
El CSV incluye dos filas vigentes, una vencida, una privada y otra sin fuente que
debe rechazarse. El campo `publica` usa `true`/`false`.

Elio amplía casos y crea medición de página correcta en top-5, validez de citas y
corpus vacío. Para preguntas sin evidencia anota ese hecho y evalúa distractores;
no exigir lista vacía por consulta sin respuesta sin especificar un umbral de
recuperación. Abstención y respaldo de respuestas generadas se evaluarán al
implementar generación. Actualizar Overleaf queda pendiente y no bloquea código.
