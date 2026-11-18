# Sprint 5 · Entrega de Henry

El 18 de noviembre de 2026 se verificaron H1 y H2 del cambio OpenSpec
`sprint-05-corpus-documental` con documentos sintéticos y PostgreSQL 16.16
con pgvector 0.8.7. [Tareas del cambio][tareas]

## H1 · Procedencia y reemplazo de versión

La [prueba de integración PostgreSQL][prueba] ingiere dos PDF con el mismo título
y distintos IDs. Verifica el ID, SHA-256, página física y fuente de todos los
fragmentos recuperados. Tras ingerir la revisión bajo el mismo ID, comprueba
que la versión anterior desaparece de la búsqueda y que el segundo PDF
conserva su procedencia. La prueba usa un codificador determinista para
comprobar el filtro y los metadatos en la base real.

Con `RAG_TEST_DATABASE_URL` apuntando a una base PostgreSQL de pruebas cuyo
nombre termine en `_test`, el fixture migra y elimina un esquema propio.

```sh
uv run --no-sync pytest -q tecnologia/rag/tests/test_postgres_engine.py \
  -k multiple_pdfs_keep_provenance
```

## H2 · Aislamiento y recuperación con E5

El [reporte JSON][reporte] se generó con `intfloat/multilingual-e5-small` en CPU,
revisión `614241f622f53c4eeff9890bdc4f31cfecc418b3`. Los cinco casos de EL1
encontraron el pasaje esperado en primera posición. Los casos de revisión
excluyeron la versión anterior y las búsquedas en ambos corpus excluyeron
los documentos del otro corpus.

| Caso | Documento esperado | SHA-256 (prefijo) | Página | Posición |
| --- | --- | --- | ---: | ---: |
| S5-01 | s5-hemeroteca | `3c21565a` | 2 | 1 de 4 |
| S5-02 | s5-huerto | `ca5373bd` | 1 | 1 de 4 |
| S5-03 | s5-hemeroteca | `1bfcc88f` | 2 | 1 de 4 |
| S5-04 | s5-huerto | `ca5373bd` | 2 | 1 de 4 |
| S5-05 | s5-hemeroteca-auxiliar | `0a0638eb` | 1 | 1 de 1 |

El contraste combinó temporalmente el commit H1
`bc8e8a7217b6079f89f6470c4d1ec07b2425a5ce` y el commit del [PR #41][dependencia]
`a8d70795840d1aca9dd6957d6a6c9b43dc604e14`. El árbol combinado fue
`bde4bfc8fec3a24d52fbf693be439b53034f7133`. El #41 aporta el inventario,
los PDF y los casos. El SHA-256 del reporte es
`085b1a65aec0567b5bd905881a50d33ee6e42aaba1e38dd1f024139a50906ab3`.

Para repetir el contraste, usar ese candidato con las dependencias de
`uv.lock`, `WILLAKUY_TEST_ADMIN_URL` apuntando al PostgreSQL aislado y un
manifiesto local verificado de E5. El evaluador del #41 crea, migra y elimina
su propia base temporal.

```sh
uv run --no-sync python -m tecnologia.rag.tests.evaluar_corpus_s5 \
  --modelo /ruta/al/willakuy-model.json --salida .artifacts/s5/contraste-h2.json
```

## Regresión

La suite `python -m tecnologia.infra.test_python` pasó con PostgreSQL y E5
reales en la rama de Henry (693 pruebas y 71 subcasos) y en el candidato
combinado (711 pruebas y 71 subcasos). OpenSpec 1.14.1 validó los ocho elementos
del candidato en modo estricto, incluido el cambio del Sprint 5. Ruff aprobó
el análisis y el formato en ambos árboles.

Esta evidencia queda disponible para el contraste de Elio en EL2 y para el
recorrido integrado de Jhonathan en I2.

[tareas]: https://github.com/WillimasRusbelths/WILLAKUY/blob/fd3e7d6ca298113690119ab54aa5c739800373e8/openspec/changes/sprint-05-corpus-documental/tasks.md
[prueba]: ../../tecnologia/rag/tests/test_postgres_engine.py
[reporte]: evidencia-s5-henry/contraste-h2.json
[dependencia]: https://github.com/WillimasRusbelths/WILLAKUY/pull/41
