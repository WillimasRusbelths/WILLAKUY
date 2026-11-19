# Sprint 6 · Recuperación documental tras restaurar

H1 y H2 siguen el cambio OpenSpec `sprint-06-respaldo-restauracion`.
El ensayo documental usa el corpus sintético de S5 y toma la copia con la revisión
de la hemeroteca activa. [Criterios de H1 y H2][tareas]

## H1 · Criterio y pruebas

Para aprobar un caso, ambas búsquedas deben recuperar el pasaje esperado con
el mismo ID, SHA-256 del documento, página y URL del inventario. Ninguna puede
devolver una versión o un documento excluidos por el caso. Además, el contraste
exige las mismas citas en el top-5, incluidas sus repeticiones. El orden y las
puntuaciones de similitud quedan fuera del criterio de igualdad.

Las pruebas enfocadas cubren coincidencia, cambio de posición, cambios de
procedencia o pasaje, pérdida de un fragmento, filtración de la versión anterior
y filtración del corpus auxiliar.

```sh
uv run --no-sync pytest -q tecnologia/rag/tests/evaluation/test_restauracion.py
```

## H2 · Ejecutar sobre las dos bases de I1

Preparar PostgreSQL 16 con pgvector y el manifiesto local verificado de
`intfloat/multilingual-e5-small`, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`. Migrar el origen y usar el
[CLI de inventario][inventario] para cargar base y revisión, en ese orden, en
`s5-principal`. Cargar también el inventario auxiliar en `s5-auxiliar`.
Crear una copia con `pg_dump -Fc` y restaurarla en una segunda base vacía con
`pg_restore --exit-on-error --single-transaction`.

Definir `WILLAKUY_TEST_ORIGIN_URL` y `WILLAKUY_TEST_RESTORED_URL` para esas
dos bases. El contraste solo consulta las bases, con el mismo E5 y la misma
selección de corpus en ambos lados.

```sh
uv run --no-sync python -m tecnologia.rag.tests.evaluation.restauracion \
  --modelo /ruta/al/willakuy-model.json --salida .artifacts/s6/contraste-h2.json
```

Para I2, también se puede invocar la función asíncrona
`evaluar_restauracion(origen_url, restaurada_url, manifiesto)`. El reporte
incluye el modelo, su revisión, la evidencia esperada, las exclusiones y el
top-5 de cada base. El CLI devuelve `0` si todos los casos aprueban, `1` si
hay discrepancias y `2` si se interrumpe la ejecución.

## Evidencia de la restauración documental

La comprobación de Henry ejecutó el commit
`3f60e4daf2f39162d8ec90b4b954dccbda35649d` sobre dos bases temporales,
con PostgreSQL 16.16, pgvector 0.8.7 y Alembic `0002_corpus_rag`. Se cargó
el corpus en el origen y se restauró el respaldo en la base vacía.
Las dos bases conservaron la versión anterior inactiva y sus fragmentos,
la revisión activa, el huerto y el PDF auxiliar.

| Caso | Evidencia esperada | Página | Posición en origen y restauración |
| --- | --- | ---: | --- |
| S5-03 | Hemeroteca v2 | 2 | 1 y 1 |
| S5-04 | Huerto | 2 | 1 y 1 |
| S5-05 | Hemeroteca auxiliar | 1 | 1 y 1 |

Los tres casos aprobaron. Coincidieron las citas del top-5 y se respetaron
las exclusiones en ambas bases. [Reporte JSON][reporte]

| Artefacto | SHA-256 |
| --- | --- |
| Respaldo temporal PostgreSQL | `d704dc4db38be6aa4da37213fc4297a6de58c63a320f9332402de29d6c049c47` |
| Manifiesto E5 verificado | `0fa3396210bbda6dc638d4b7a7e2124cccfc3c70f5c2e7b1073376c4ca1298d2` |
| Reporte H2 | `aac1ef1fb6aa8cdf5148489f60f123cc5432077442173697a54d374fe84d923b` |

La regresión local con PostgreSQL y E5 reales pasó 728 pruebas y 71
subcasos. OpenSpec 1.14.1 validó en modo estricto los siete elementos de
esta rama y los ocho de la rama de planificación, incluido el cambio S6.

La evidencia corresponde al ensayo documental de Henry. I2 incorporará el
contraste al recorrido del equipo con las bases de I1 y la selección de EL1.
Elio coordina el checklist compartido.

[tareas]: https://github.com/WillimasRusbelths/WILLAKUY/blob/e2e7f20ac9c1e324c283612450b6e12f69381cfc/openspec/changes/sprint-06-respaldo-restauracion/tasks.md#2-henry
[inventario]: ../api/inventario-rag.md
[reporte]: evidencia-s6-henry/contraste-h2.json
