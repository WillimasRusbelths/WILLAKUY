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

## EL2 · Matriz de aceptación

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
| Recorrido I2 | Aprobado el 18 de noviembre de 2026 (hora de Lima). Candidato del PR #45 `351a2b6`, checkout de Actions `b982d52`. Flutter abrió las cinco URL esperadas y mostró el estado vacío antes de ingestar el corpus principal. [Reporte y capturas](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44405835073/artifacts/14475121197) |
| Decisión de cierre | Aprobado por revisión técnica delegada. Williams delegó el cierre técnico del Sprint 5 en Codex el 18 de noviembre de 2026 (hora de Lima). Codex contrastó H2 e I2 sobre el candidato de integración `351a2b6` y verificó los cinco casos. [Acta de cierre](../00-gestion/cierre-s5.md) |

### Contraste técnico de H2 e I2

Codex comparó el reporte H2 con `s5/corpus-flutter/resultado.json` de I2.
Los cinco casos coinciden en fase, corpus, orden de los fragmentos, ID,
hash, página, URL y exclusiones. Ambos reportes usaron la misma revisión de E5.
La tabla resume el fragmento esperado de cada caso y el PDF abierto en Flutter.

| Caso | Documento | SHA-256 inicial | Página | Posición | PDF abierto |
| --- | --- | --- | ---: | ---: | --- |
| S5-01 | `s5-hemeroteca` | `3c21565a` | 2 | 1 de 4 | `hemeroteca-v1.pdf` |
| S5-02 | `s5-huerto` | `ca5373bd` | 1 | 1 de 4 | `huerto.pdf` |
| S5-03 | `s5-hemeroteca` | `1bfcc88f` | 2 | 1 de 4 | `hemeroteca-v2.pdf` |
| S5-04 | `s5-huerto` | `ca5373bd` | 2 | 1 de 4 | `huerto.pdf` |
| S5-05 | `s5-hemeroteca-auxiliar` | `0a0638eb` | 1 | 1 de 1 | `hemeroteca-auxiliar.pdf` |

El acta conserva la procedencia sintética del lote y la modalidad de revisión.
El [JSON de I2](../00-gestion/evidencia-s5-cierre/aceptacion-i2.json) conserva
el detalle de la ejecución.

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

