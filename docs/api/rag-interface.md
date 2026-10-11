# Contrato de recuperación RAG — S1

Contrato inicial compartido para implementar y probar módulos por separado.
Juan, Henry y Williams revisan cualquier modificación antes de cambiar consumidores.
OpenAPI define la interfaz HTTP; este archivo define la interfaz interna.

Henry entregará un paquete instalable `willakuy_rag` en `tecnologia/rag/`, con
`willakuy_rag.retrieval` como entrada pública. Se instala por dependencia local;
no copiar código RAG al backend ni modificar `sys.path`.

```python
# Interfaz objetivo: Henry implementa; Juan inyecta el proveedor en FastAPI.
class Retriever:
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

Juan prueba el adaptador con un doble **solo en tests** que implementa `buscar`;
Henry prueba extracción, chunks y búsqueda independientemente de FastAPI.
El backend de producción exige un proveedor real; no importa `tecnologia/infra/dev/` ni fixtures.
Elio prepara el evaluador contra esta misma interfaz y permite inyectar el proveedor.
Un resultado con un doble verifica el evaluador, no acredita recuperación RAG real.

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
