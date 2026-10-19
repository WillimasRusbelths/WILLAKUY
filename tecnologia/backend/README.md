# Backend WILLAKUY

FastAPI con consultas SQL de plazas, importación CSV y adaptador del paquete
RAG instalado. Forma parte del workspace Python de la raíz; no mantiene un
entorno ni lockfile independiente.

La [guía vigente](../../docs/00-gestion/arranque-s1.md) contiene instalación,
Compose, migraciones, ingestas, arranque y pruebas. Los resultados están en
[el cierre de S1](../../docs/00-gestion/cierre-s1.md).

Desde la raíz, con Python 3.12 y uv 0.12.23:

```bash
uv sync --locked --all-packages --group acceptance
uv run --no-sync python -m tecnologia.infra.test_python
```

El runner exige `WILLAKUY_TEST_ADMIN_URL` y `RAG_TEST_MODEL_MANIFEST`, crea sus
propias bases PostgreSQL 16 y ejecuta pruebas con pgvector/modelo reales.
Para desarrollo aislado sin DB/modelo se puede seleccionar explícitamente
`uv run --no-sync pytest tecnologia/backend/tests -m 'not postgres' -q`.

Fábrica configurada: `willakuy_rag.retrieval:crear_retriever`. Alembic mantiene
una sola cadena: `0001_plazas` → `0002_corpus_rag`. El proveedor no crea tablas
al consultar. El backend devuelve 422 por entrada inválida y 503 por DB/modelo
no disponibles, conservando el contrato de errores sin respuestas ficticias.
