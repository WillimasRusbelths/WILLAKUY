# Evidencia S3 — evaluación de Elio

Ejecución de desarrollo: 2026-11-01. Base remota
`c90b9d9caee8cbe35432db3e0b43f3d437df725c` (PR #23 integrado).
Se reconstruyó un snapshot parcial local para probar la sección aislada porque
el clon HTTPS requiere autenticación; publicación por GitHub sobre el árbol remoto
completo. No confundir los commits locales del snapshot con ancestros remotos.

## Identidades

- PDF SHA-256: `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`.
- Archivo `casos.json` SHA-256: `7b849608733b41e35aa699f637b7dda4f94f96e0ec9e7b499c358c4fbe73c305`.
- Dataset JSON canónico SHA-256: `131d9c67c9c28056c6b4d138a80f89d5b33552c7cf30b0ba65ee657d3780c58e`.
- Las fuentes/evaluador publicados se identifican por el commit de este PR;
  su conjunto de hashes queda en `verificacion.json`.

## Comprobaciones y reproducción

```bash
python -m unittest tecnologia.rag.tests.evaluation_respuestas.test_evaluation_respuestas -v
ruff check tecnologia/rag/tests/evaluation_respuestas
ruff format --check tecnologia/rag/tests/evaluation_respuestas
python -m tecnologia.rag.tests.evaluation_respuestas.dobles --salida /tmp/s3-dobles-nuevo
python -m tecnologia.rag.tests.evaluation_respuestas \
  --ejecucion /tmp/s3-dobles-nuevo/ejecucion.json \
  --revisiones /tmp/s3-dobles-nuevo/revisiones.json \
  --salida /tmp/s3-reporte-nuevo
```

26 pruebas aprobadas y Ruff/formato aprobados. Localmente se usó `uvx --from
ruff==0.17.1 ruff`, la versión ya fijada por el proyecto; pypdf 6.10.0 instalado.
El último comando devuelve 1 porque hay tres casos con fallos sembrados.
Una referencia totalmente controlada pasa 11/11, pero devuelve 3 por ser doble,
como verifica la prueba de CLI. Nunca se convierte en aceptación real.

[Reporte de fallos](dobles/reporte.md) · [JSON completo](dobles/reporte.json) ·
[Entrada](dobles/ejecucion.json) · [Juicios sembrados](dobles/revisiones.json).
Se conservan salida/contexto/revisión completos. La falta de respaldo se comprueba
con un juicio negativo explícito, no equiparando cita válida a respaldo.

No se ejecutó regresión completa DB/E5/Flutter: no cambió producto y este entorno
aislado solo prueba el nuevo evaluador. No se atribuye ejecución remota de CI antes
de que ocurra. El fallo inicial de desarrollo con cuerpos `null`/lista se corrigió
con normalización defensiva y se conservó como regresión en los tests.

## Bloqueo real verificable

`bloqueo-real.json` registra rutas ausentes y PRs contrastados. Main todavía no
contiene J1/H1/H2/H3/I1. No hay proveedor real S3 al que conectar esta evaluación.
No se fabricaron respuestas ni perfil/digests; no se ejecutó Ollama independiente
para sustituir el servicio que Henry tiene asignado. EL2 real continúa pendiente.

Al llegar los componentes: contrastar J1, capturar contexto efectivo de H2 sin
reconstruirlo desde otro GET, ejecutar corpus cargado/vacío en DBs propias y revisar
semántica por afirmación. Conservar todos los intentos y sus identidades, incluidos
fallos. [Formato y CLI](../../../tecnologia/rag/tests/evaluation_respuestas/README.md).
