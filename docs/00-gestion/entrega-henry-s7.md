# Sprint 7 · Perfil E5 y recuperación documental del piloto interno

La entrega verifica H1 y H2 del cambio OpenSpec
`sprint-07-ensayo-piloto-interno`. Usa Docker Compose, la API real y el
corpus sintético de S5. [Criterios de OpenSpec][tareas]

## H1 · Verificar el perfil dentro de la API

Preparar los artefactos con `willakuy-rag descargar-modelo` en el host y
configurar `RAG_MODEL_DIR` con el directorio verificado. El [Compose de
referencia][compose] lo monta en `/models` en solo lectura. La API usa
`RAG_MODEL_MANIFEST=/models/willakuy-model.json` y arranca con
`HF_HUB_OFFLINE=1` y `TRANSFORMERS_OFFLINE=1`.

Con el servicio `api` ya iniciado, comprobar desde el directorio raíz y
con las mismas opciones de proyecto y entorno usadas para arrancar Compose.

```sh
docker compose -p willakuy-s7-henry --env-file /ruta/al/ensayo.env \
  -f tecnologia/infra/compose.yaml exec -T api /app/.venv/bin/python - \
  < tecnologia/rag/tests/evaluation/perfil_e5.py
```

El comprobador verifica la integridad de los artefactos, la revisión fijada,
el SHA-256 del manifiesto, el montaje y el modo offline. Devuelve `0` si
aprueba o `1` si falla. Una copia de prueba con un manifiesto inválido
debe reportar `manifiesto_invalido`. Después de volver a montar el directorio
válido y recrear la API del ensayo, esperar a que
`GET /api/v1/documentos/disponibilidad` responda `200`.

## H2 · Contrastar la recuperación por HTTP

En la base aislada, cargar el inventario auxiliar en `s5-auxiliar` y los
inventarios base y revisión, en ese orden, en `s5-principal`. Arrancar la
API con `RAG_CORPUS=s5-principal`. Reutilizar el [CLI de inventario][inventario].

```sh
uv run --no-sync python -m tecnologia.rag.tests.evaluation.piloto \
  --api http://127.0.0.1:8107 --salida .artifacts/s7/busqueda.json
```

El comando usa los casos de revisión del corpus principal (`S5-03` y
`S5-04`). Para I2, se puede seleccionar uno con `--caso` o invocar
`verificar_recuperacion(cliente, ids_casos)`. El reporte conserva el
estado HTTP, la posición del pasaje esperado, documento, versión, página,
fuente y exclusiones por caso. El CLI devuelve `0` cuando los casos
aprueban, `1` ante una discrepancia y `2` si se interrumpe la ejecución.

## Ensayo real y evidencia

GitHub Actions ejecutó el Compose de referencia con el commit
`5193b5fe412c3394a41922a092604448cf5ecfd7`. El manifiesto verificado
corresponde a `intfloat/multilingual-e5-small`, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`. La comprobación se ejecutó
dentro del contenedor y confirmó el modo offline y el montaje en solo lectura.
[Ejecución][run]

Al montar una copia con manifiesto inválido, la disponibilidad y la búsqueda
documentales devolvieron `503 SERVICIO_NO_DISPONIBLE`. Salud SQL y el listado
de plazas devolvieron `200`. Al restaurar el manifiesto válido y recrear la API,
ambos casos volvieron a devolver el pasaje esperado en primera posición y
conservaron las exclusiones de versión y corpus.

| Caso | Resultado esperado | Página | HTTP inicial y recuperado |
| --- | --- | ---: | --- |
| S5-03 | Hemeroteca v2 | 2 | 200 y 200 |
| S5-04 | Huerto | 2 | 200 y 200 |

El [reporte JSON][reporte] reúne los resultados del [artefacto de Actions][artefacto].
La regresión de Python en la nube pasó 762 pruebas y 71 subcasos con
PostgreSQL y E5 reales, incluidas 18 pruebas enfocadas. OpenSpec 1.14.1
validó los ocho elementos en modo estricto.

Para este ensayo se usaron el perfil de referencia y los casos versionados
de S5. La aceptación I2 incorporará el contraste con el perfil de I1 y la
matriz de EL1. Elio coordina la actualización del checklist compartido.

[tareas]: ../../openspec/changes/sprint-07-ensayo-piloto-interno/tasks.md#2-henry
[compose]: ../../tecnologia/infra/compose.yaml
[inventario]: ../api/inventario-rag.md
[reporte]: evidencia-s7-henry/ensayo.json
[run]: https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44623880158
[artefacto]: https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44623880158/artifacts/14579042054
