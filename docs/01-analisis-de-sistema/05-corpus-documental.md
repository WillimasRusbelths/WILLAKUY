# Sprint 5 · Corpus y evaluación documental

Elio es responsable de los casos y de contrastar la aceptación. El lote
versionado es sintético. Las URL de `example.org` son destinos de prueba para
comprobar la procedencia y el enlace emitido. Las muestras institucionales
siguen pendientes de autorización.

## EL1 · Lote y fases

Los [archivos de prueba](../../tecnologia/rag/tests/fixtures/corpus-s5/) tienen
texto extraíble y página visible. Usar el
[inventario base](../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-base.json)
en el corpus `s5-principal` y el
[inventario auxiliar](../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-auxiliar.json)
en `s5-auxiliar` dentro de la misma base temporal. Ejecutar los casos de fase
base. Ingerir luego la
[revisión](../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-revision.json)
en el principal y ejecutar los casos de fase revisión.

La hemeroteca conserva el ID `s5-hemeroteca`. Cambia de martes a las nueve en
la primera versión a jueves a las tres en la segunda, en la página 2. El huerto
es el segundo documento del corpus principal. El PDF auxiliar usa el mismo
título que la hemeroteca y un horario distinto para comprobar el aislamiento.
Los inventarios fijan el hash y la URL exactos de cada archivo.

## EL2 · Matriz preparada para la aceptación

Para cada [caso versionado](../../tecnologia/rag/tests/fixtures/corpus-s5/casos.json),
buscar con límite 5. El resultado esperado debe aparecer con el ID, hash y URL
del inventario, la página indicada y el pasaje. Los archivos excluidos no deben
aparecer en el top-5. Los distractores de página pueden aparecer, pero por sí
solos no satisfacen el caso.

| Caso | Evidencia esperada | Contraste local con E5 y PostgreSQL |
| --- | --- | --- |
| S5-01 | Horario original en hemeroteca v1, página 2. | Posición 1 de 4. Procedencia y exclusiones verificadas. |
| S5-02 | Bandejas de fibra de coco, huerto página 1. | Posición 1 de 4. Procedencia y exclusiones verificadas. |
| S5-03 | Horario revisado, hemeroteca v2 página 2. Excluir la versión anterior y la hemeroteca auxiliar. | Posición 1 de 4. Procedencia y exclusiones verificadas. |
| S5-04 | Regadera y guantes, huerto página 2, tras el reemplazo de la hemeroteca. | Posición 1 de 4. Procedencia y exclusiones verificadas. |
| S5-05 | Horario del corpus auxiliar, página 1. Excluir los documentos del corpus principal. | Posición 1 de 1. Procedencia y exclusiones verificadas. |

El contraste se ejecutó el 17 de noviembre de 2026 en una base temporal
migrada, con pgvector y `intfloat/multilingual-e5-small` en la revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`. Se usaron los inventarios y el
[CLI versionado](../api/inventario-rag.md), y se compararon los resultados del
recuperador con el ID, hash, página, URL, pasaje y exclusiones esperados.

### Acta de revisión de EL2

| Evidencia | Registro |
| --- | --- |
| Contraste preliminar de Elio | Registrado el 17 de noviembre de 2026 (hora de Lima). Los cinco casos aprobaron en el candidato `f25e143`. [PR #41](https://github.com/WillimasRusbelths/WILLAKUY/pull/41) |
| Reporte H2 de Henry | Contrastado el 18 de noviembre de 2026 (hora de Lima). Los cinco casos coinciden con el contraste de Elio en ID, hash, página, URL, posición y exclusiones, con la misma revisión de E5. Los dos reportes tienen el mismo SHA-256. [PR #43](https://github.com/WillimasRusbelths/WILLAKUY/pull/43) · [Reporte H2 del commit `fe26bbd`](https://github.com/WillimasRusbelths/WILLAKUY/blob/fe26bbdd745a67b03262e163918ff8570778c93f/docs/00-gestion/evidencia-s5-henry/contraste-h2.json) |
| Recorrido I2 de Jhonathan | Pendiente. I1 verificó el entorno aislado con un PDF de respaldo reutilizado. Para contrastar I2 se necesita el lote EL1 y el reporte de Flutter que muestre la fuente abierta para cada documento y el reemplazo de la versión de la hemeroteca. Registrar el commit probado, el reporte y las capturas. [PR #42 de I1](https://github.com/WillimasRusbelths/WILLAKUY/pull/42) |
| Decisión conjunta | Pendiente. Registrar la fecha, participantes, candidato revisado y decisión cuando se hayan contrastado H2 e I2. |

### Reproducir el contraste

Desde la raíz del repositorio, definir `WILLAKUY_TEST_ADMIN_URL` para PostgreSQL
16 con pgvector en el entorno aislado de pruebas. Usar un manifiesto local
verificado del modelo E5.

```text
uv run python -m tecnologia.rag.tests.evaluar_corpus_s5 --modelo ruta/al/willakuy-model.json --salida .artifacts/s5/contraste.json
```

El contraste crea, migra y elimina su propia base temporal. El JSON conserva
los resultados de ingesta, la revisión de E5 y el top-5 de cada caso con ID,
hash, página, URL, posición esperada y exclusiones. Usar un archivo de salida
nuevo para conservar ejecuciones previas. El comando devuelve `0` si aprueba,
`1` si hay casos fallidos y `2` si la ejecución se interrumpe.

Al incorporar el reporte de I2 en la matriz, contrastar la recuperación y la
procedencia que se observan desde Flutter con el JSON de H2.
