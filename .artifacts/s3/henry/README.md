# Evidencia S3 de Henry (H1/H2/H3)

Evidencia **compartible** de la entrega [`entrega-henry-s3.md`](../../../docs/00-gestion/entrega-henry-s3.md).
Los archivos listados son los originales, sin editar; los SHA-256 permiten comprobarlo. No contienen claves,
DSN reales ni datos personales (revisado por búsqueda de `bearer`, `authorization`, `api key`, `sk-`, `password`,
DSN con credenciales y rutas de usuario). `.artifacts/` está ignorado por git: estos archivos se añadieron con
`git add -f`, como la evidencia de `.artifacts/s3/evaluacion/`. Lo no listado (lanzador local con rutas de la
máquina, resumen del 2026-11-04 con estado de entorno obsoleto) queda fuera a propósito.

**Alcance común.** Corpus y PDF **sintéticos** (`tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf`,
SHA-256 `504df529…3110`). Un solo equipo. No es la API integrada, ni Flutter, ni aceptación del sprint, ni
revisión del equipo. La lectura de respaldo de los casos la hizo el asistente de IA; los informes conservan
`revision_semantica: "no realizada"`.

## Smoke real con BeatAPI (`glm-5.3-flash-free`)

| Archivo | Recuperador | Casos | Resultado | SHA-256 |
|---|---|---|---|---|
| `smoke-beatapi-20261104T014824Z.json` | sintético (controlado) | positivo, negativo | positivo `respondida`; negativo **429** | `cae54982…f822` |
| `smoke-beatapi-20261104T015624Z.json` | sintético (controlado) | negativo | `sin_evidencia` | `5349db90…70b2` |
| `smoke-beatapi-20261111T003742Z.json` | **real** (E5 + pgvector) | positivo, negativo | positivo `respondida` (F1, pág. 2); negativo **429** | `940d655e…0c61` |
| `smoke-beatapi-20261111T005213Z.json` | **real** | negativo | `sin_evidencia`; total 31,281 s por la carga perezosa de E5 dentro de la medición | `d57af431…fb4d` |
| `smoke-beatapi-20261111T010452Z.json` | **real**, E5 preparado antes | negativo | `sin_evidencia`; total 7,219 s (LLM 7,000 s, recuperación 0,219 s) | `9fa02768…5c7e` |

**Recuento por caso.** *Positivo* (con cita): 2 ejecuciones, ambas `respondida` con cita a la página 2 (2026-11-04: F2; 2026-11-11: F1); la revisión de respaldo la hizo el **asistente de IA**, no una persona ni el equipo. *Negativo*: 5 intentos = 3 `sin_evidencia` y 2 errores 429.

Los 429 son **errores del proveedor** (`proveedor_limitado`), no abstenciones; no se reintentaron. Los informes
del 2026-11-04 son anteriores al desglose por etapas y a `preparar()` previo.

## Otras evidencias (`20261110/`)

| Archivo | Qué es | SHA-256 |
|---|---|---|
| `rag-postgres-e5-real.txt` | 24 pruebas `postgres`/`real_model` con E5 y PostgreSQL 16/pgvector reales | `15714a93…93e8` |
| `retriever-real-llm-simulado.txt` | Recuperador real → servicio y adaptador con LLM **simulado** | `ba6b9a7e…7c30` |
| `medicion-etapas-recuperador.json` | Tres procesos nuevos (tres objetos JSON seguidos): carga de E5 ≈ 21–23 s, búsqueda en caliente ≈ 0,2 s. Sin LLM | `85e4bb0b…2593` |
| `revision-positivo-smoke-20261111T003742Z.md` | Revisión del positivo (respaldado) por el **asistente de IA** | `8f9df11c…6b00` |
| `integracion_backend_pr28_referencia.py` | Comprobación **de referencia** (no es parte de la suite; el nombre evita que pytest la recoja) del backend del PR #28 en el commit `57890b63155f9a3dda7cc6294477e89bb3907bc6`, con el adaptador de Henry, `httpx.MockTransport` como proveedor y el recuperador controlado del PR; 6 casos + 35 del PR = 41. Sin red, DB, E5 ni plazo de 25 s; la cabecera del archivo indica cómo reproducirla | `8ff099d3…a65b` |
| `httpx-uv-lock.diff` | Diff de `uv.lock` al declarar `httpx` en el paquete RAG (copia temporal, `uv 0.13.7`); incluye deriva ajena que debe descartarse | `65411599…60f9` |

Comprobación: `sha256sum smoke-beatapi-*.json 20261110/*` desde esta carpeta. Un `.gitattributes` local
(`* -text`) conserva los bytes originales (incluidos los saltos de línea de Windows) para que los SHA-256 coincidan
tras clonar.
