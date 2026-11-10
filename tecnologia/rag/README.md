# Módulo RAG (`willakuy_rag`)

Recuperación documental de WILLAKUY: lee PDFs con texto, los fragmenta por página,
calcula embeddings multilingües E5 en CPU, los guarda en PostgreSQL/pgvector y
devuelve fragmentos con documento, versión (SHA-256 del PDF), página y fuente.

**Alcance.** La recuperación integrada (S1/S2) no genera respuestas ni usa un LLM, y no hace
OCR; `src/willakuy_rag/api/` y `logs/` contienen únicamente `.gitkeep`. Los componentes de
respuesta de S3 (`respuestas/`, `prompts/`, `llm/`) son trabajo aislado **no integrado**:
ver la [sección 12](#12-s3-h2-respuesta-documental-en-construcción-no-integrada).
Las plazas y su vigencia salen de SQL en el backend, no de este módulo. El texto de
un PDF es dato, nunca una instrucción ejecutable.

El paquete (`willakuy-rag`, Python 3.12) se instala en el workspace de la raíz junto
al backend, con un único `uv.lock`; no es un servicio independiente.

Documentos relacionados (se enlazan, no se repiten aquí):
[guía de arranque](../../docs/00-gestion/arranque-s1.md) ·
[contrato interno RAG](../../docs/api/rag-interface.md) ·
[contrato HTTP](../../docs/api/openapi.yaml) ·
[evaluación de recuperación](tests/evaluation/README.md) ·
[diseño de S2](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/design.md) ·
[evidencia histórica de S1](../../docs/00-gestion/entrega-henry-s1.md)

## 1. Estado de este documento

Describe el ciclo integrado de S2: H1/H2 llegaron a `main` mediante los PR #15/#16
y el backend mediante #18. Esta revisión actualiza la documentación de #17 para
que corresponda con esas implementaciones. La aceptación final y sus límites
se registran en [la ejecución de S2](../../docs/00-gestion/ejecucion-s2.md).

| Capacidad | Estado | Referencia |
|---|---|---|
| Ingesta, búsqueda, CLI y carga diferida independiente | Implementada | este documento |
| `preparar()` explícita e idempotente (H1) | Integrada | PR #15 |
| `comprobar_disponibilidad()` (H2) | Integrada | PR #16 |
| Preparación por lifespan y disponibilidad HTTP (J2) | Integrada | PR #18; `GET /api/v1/documentos/disponibilidad` |

### Evidencia histórica de las entregas individuales

La columna «Origen» distingue las ejecuciones locales de las de GitHub Actions (CI).
El CI ejecuta la suite completa, con PostgreSQL 16/pgvector y el modelo E5 de
revisión fija (sección 9).

| Alcance | Resultado | Origen |
|---|---|---|
| `main`, sin PostgreSQL ni E5 real | 65 pasadas, 10 deseleccionadas, 45 subtests | ejecución local histórica sobre `75ca8a6` |
| H1, sin PostgreSQL ni E5 real | 19 pasadas, 1 deseleccionada | ejecución local en la rama de H1 |
| H1, modelo E5 real (`real_model`) | 1 pasada en 27,67 s; Windows, Python 3.12.2 | **reportado por el autor de H1**; sin fecha registrada; evidencia local, no CI |
| H2, sin PostgreSQL ni E5 real | 76 pasadas, 23 deseleccionadas | ejecución local en la rama de H2 |
| `main`, suite completa | 206 pasadas, 45 subtests | CI, run `39811875882` (push a `main`, `75ca8a6`) |
| H1, suite completa | 226 pasadas (206 + 20), 45 subtests; aprobado | CI, run `40238662106`, commit `d78ff91`; +20 = 19 unitarias + 1 `real_model` de H1 (por totales) |
| H2, suite completa | 230 pasadas (206 + 24), 45 subtests, sin omitidas; 3 de 3 verificaciones aprobadas | CI, run `40334046955`, commit `752a70c`; +24 = 11 sin DB + 10 con PostgreSQL + 3 con PostgreSQL y E5 real (por totales) |

Cómo leer el CI: `pytest -q` no imprime nombres de prueba, así que la ejecución de
los casos nuevos se deduce de los totales (sin pruebas omitidas ni deseleccionadas)
y no de una lista por nombre. Un primer run de H2 (`40323756589`) falló por un
defecto del doble de una prueba y se corrigió en `752a70c`, sin cambios en el motor.
Esta evidencia es del módulo con servicios reales; **no** sustituye la aceptación
integrada de la API (arranque en frío, preparación al iniciar, caída real de la DB).

Las pruebas con dobles verifican concurrencia, contadores de carga y manejo de
fallos; no acreditan calidad semántica de la recuperación.

## 2. Estructura

| Módulo (`src/willakuy_rag/`) | Responsabilidad |
|---|---|
| `config.py` | `Settings` y su lectura desde el entorno, con validación |
| `ingestion/` | `extract_pdf`: texto por página y versión SHA-256 |
| `chunking/` | `split_pages`: fragmentos que no cruzan páginas |
| `embeddings/` | `model.json`, `ModelManifest`, `download_model`, `E5Encoder` |
| `vectordb/` | `PgVectorStore`: persistencia y búsqueda en pgvector |
| `retrieval/` | `Retriever` y la fábrica `crear_retriever` |
| `cli.py` | comando `willakuy-rag` |
| `utils/` | `RagUnavailableError`, `PdfIngestionError` |
| `respuestas/`, `prompts/`, `llm/` | S3 H2, no integrado: ver sección 12 |

Las pruebas están en `tests/`; las fixtures sintéticas, en `tests/fixtures/`.

## 3. Preparar el entorno

Desde la raíz del repositorio, con Python 3.12 y uv (la guía fija uv 0.12.23; las
banderas usadas existen también en uv 0.13.1):

```bash
uv sync --locked --all-packages --group acceptance
```
```powershell
uv sync --locked --all-packages --group acceptance
```

## 4. Modelo E5 y manifiesto

`model.json` fija `intfloat/multilingual-e5-small`, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, licencia MIT, 384 dimensiones, pooling
medio, normalización, y los prefijos `query: ` y `passage: `. Los pesos no van en Git.

La descarga es un paso explícito y previo; el motor nunca descarga al consultar. Se
verifica cada archivo contra el hash de origen y se escribe `willakuy-model.json`
con el SHA-256 de todos los artefactos. El destino debe estar vacío o contener ya
el manifiesto verificado. `--revision` admite otro SHA de 40 caracteres; sin él se
usa la revisión de `model.json`.

```bash
export HF_HOME="$HOME/.cache/huggingface" HF_HUB_DISABLE_XET=1 HF_HUB_VERBOSITY=error
uv run --no-sync willakuy-rag descargar-modelo --destino "$HOME/.cache/willakuy/e5"
```
```powershell
$env:HF_HOME = "$HOME\.cache\huggingface"; $env:HF_HUB_DISABLE_XET = '1'; $env:HF_HUB_VERBOSITY = 'error'
uv run --no-sync willakuy-rag descargar-modelo --destino "$env:LOCALAPPDATA\Willakuy\models\e5"
```

Salida: `{"manifiesto": "<ruta>/willakuy-model.json"}`. Esa ruta es `RAG_MODEL_MANIFEST`.

**Qué se verifica y cuándo.** `ModelManifest` se construye en `crear_retriever()` y
calcula el SHA-256 de todos los archivos, rechaza rutas fuera del directorio, exige
el perfil fijado y comprueba módulos y pooling. Un manifiesto ausente, un artefacto
ausente o alterado, o un perfil distinto produce `RagUnavailableError`. La carga
usa `local_files_only=True`, `trust_remote_code=False` y `weights_only=True`, en CPU
con `RAG_CPU_THREADS` hilos, y exige 384 dimensiones y longitud máxima 512.

## 5. PostgreSQL y pgvector

El módulo necesita PostgreSQL 16 con la extensión `vector`. **No crea tablas:** las
crean las migraciones del backend (`0001_plazas` → `0002_corpus_rag`), que añaden
`rag_corpus`, `rag_documento` y `rag_fragmento` (columna `vector(384)`). Si faltan,
las operaciones fallan con `RagUnavailableError`. Compose, migraciones y arranque
están en la [guía](../../docs/00-gestion/arranque-s1.md).

**Puertos 55432 y 55435.** Son entornos distintos, no intercambiables:

| Puerto | Origen | Uso |
|---|---|---|
| `55432` | `tecnologia/infra/compose.yaml` (`DB_PORT`, valor de `tecnologia/infra/.env.example`) | base del proyecto levantada con Compose; imagen `pgvector/pgvector:0.8.1-pg16` |
| `55435` | `tecnologia/rag/.env.example` (base `willakuy_rag_test`) | contenedor propio `willakuy-rag-test` de las pruebas de S1 del autor del módulo; independiente de Compose ([evidencia](../../docs/00-gestion/entrega-henry-s1.md)) |

`tecnologia/rag/.env.example` es un ejemplo sintético que **no se carga solo**:
ajuste `DATABASE_URL` al puerto y la base del entorno que use. No se versionan
credenciales reales ni archivos `.env`.

## 6. Configuración

`Settings.from_env()` lee estas variables. Cualquier valor inválido produce
`RagUnavailableError("Configuración o modelo RAG no disponible.")` en la fábrica.

| Variable | Obligatoria | Defecto | Regla |
|---|---|---|---|
| `DATABASE_URL` | sí | — | `postgresql://` o `postgresql+psycopg://` (se normaliza) |
| `RAG_MODEL_MANIFEST` | sí | — | ruta a `willakuy-model.json` |
| `RAG_CORPUS` | no | `piloto` | `[a-zA-Z0-9_-]`, 1 a 80 caracteres |
| `RAG_CHUNK_TOKENS` | no | `256` | 16 a 480 |
| `RAG_OVERLAP_TOKENS` | no | `32` | 0 hasta menos que `RAG_CHUNK_TOKENS` |
| `RAG_CPU_THREADS` | no | `2` | 1 a 16 |

`WILLAKUY_RAG_FACTORY=willakuy_rag.retrieval:crear_retriever` es una variable del
proceso del backend, no de este módulo. Un mismo PDF (mismo hash) con otros
metadatos o con otra fragmentación se rechaza (`ValueError`).

```bash
export DATABASE_URL='postgresql+psycopg://USUARIO:CLAVE_LOCAL@127.0.0.1:PUERTO/BASE'
export RAG_MODEL_MANIFEST="$HOME/.cache/willakuy/e5/willakuy-model.json"
```
```powershell
$env:DATABASE_URL = 'postgresql+psycopg://USUARIO:CLAVE_LOCAL@127.0.0.1:PUERTO/BASE'
$env:RAG_MODEL_MANIFEST = "$env:LOCALAPPDATA\Willakuy\models\e5\willakuy-model.json"
```

## 7. CLI `willakuy-rag`

| Subcomando | Requiere DB y modelo | Resultado |
|---|---|---|
| `descargar-modelo --destino DIR [--revision SHA]` | no (usa red) | `{"manifiesto": ...}` |
| `extraer ARCHIVO --documento-id --titulo --fuente-url` | no | documento extraído (JSON) |
| `ingerir ARCHIVO --documento-id --titulo --fuente-url` | sí | `estado` `indexado` o `existente`, páginas y fragmentos |
| `buscar CONSULTA [--limite N]` | sí | `{"consulta", "resultados": [...]}`; `[]` si el corpus está vacío |

Salidas: `0` correcto; `2` entrada inválida (`ENTRADA_INVALIDA`: PDF cifrado o sin
texto extraíble, fuente no HTTP(S) o con credenciales, consulta o límite fuera de
rango); `3` `SERVICIO_NO_DISPONIBLE` (modelo, DB, migraciones o firma). Los mensajes
son fijos y no incluyen rutas ni credenciales.

**Ejemplo sin base de datos ni modelo.** Se comprobó en Windows invocando
directamente el script `willakuy-rag` del entorno local (3 páginas y versión
`504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`); el envoltorio
`uv run --no-sync` no se ejecutó:

```bash
uv run --no-sync willakuy-rag extraer tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf \
  --documento-id doc-demo-001 --titulo 'Convocatoria sintética de prueba' \
  --fuente-url https://example.org/fixtures/convocatoria-sintetica.pdf
```
```powershell
$env:PYTHONUTF8 = '1'
uv run --no-sync willakuy-rag extraer tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf `
  --documento-id doc-demo-001 --titulo 'Convocatoria sintética de prueba' `
  --fuente-url https://example.org/fixtures/convocatoria-sintetica.pdf
```

**Ingesta y búsqueda** (necesitan `DATABASE_URL`, migraciones y modelo; la sintaxis
sigue la CLI real; la aceptación integrada ejecuta ingesta y búsqueda con servicios reales):

```bash
uv run --no-sync willakuy-rag ingerir tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf \
  --documento-id doc-demo-001 --titulo 'Convocatoria sintética de prueba' \
  --fuente-url https://example.org/fixtures/convocatoria-sintetica.pdf
uv run --no-sync willakuy-rag buscar 'Qué formulario se requiere para postular?' --limite 3
```
```powershell
uv run --no-sync willakuy-rag ingerir tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf `
  --documento-id doc-demo-001 --titulo 'Convocatoria sintética de prueba' `
  --fuente-url https://example.org/fixtures/convocatoria-sintetica.pdf
uv run --no-sync willakuy-rag buscar 'Qué formulario se requiere para postular?' --limite 3
```

Los fixtures son sintéticos (`example.org`); no son fuentes oficiales. Una sesión
histórica con modelo y PostgreSQL reales está registrada en la
[evidencia de S1](../../docs/00-gestion/entrega-henry-s1.md).

## 8. Ciclo de vida del motor

### 8.1 Búsqueda (en `main`)

`crear_retriever()` (síncrona) construye `Settings`, verifica el manifiesto (E/S
pesada: hash de todos los pesos) y crea el encoder **sin cargar el modelo** y el
store **sin conectar**. `Retriever.buscar(consulta, limite=5)` es asíncrona:

1. Valida: consulta no vacía de hasta 500 caracteres, `limite` entero de 1 a 5; si no, `ValueError`.
2. En un hilo, comprueba la conexión, la firma y la dimensión del corpus y si hay documentos activos. Sin documentos activos devuelve `[]` y **no codifica nada**.
3. Codifica la consulta (carga diferida en CLI/evaluador; en la API se reutiliza el modelo preparado) y busca por distancia coseno entre fragmentos de documentos activos.
4. Devuelve diccionarios con `documento_id`, `titulo`, `version`, `pagina`, `texto`, `fuente_url` y `puntuacion`, ordenados por similitud, como máximo `limite`. `puntuacion` no es una probabilidad de veracidad.

Cualquier fallo de DB, modelo o firma lanza `RagUnavailableError`; no hay resultados de ejemplo.

### 8.2 Preparar (H1 integrada)

`await retriever.preparar()` carga el modelo y comprueba un vector técnico real
(texto fijo con el prefijo de consulta, 384 dimensiones, finito, normalizado) antes
de dar éxito. No consulta la DB ni el corpus y no descarga. Solo publica un modelo
completamente válido; si algo falla no queda estado parcial. Es idempotente: una
instancia ya preparada vuelve de inmediato, sin recargar.

### 8.3 Comprobar disponibilidad (H2 integrada)

`await retriever.comprobar_disponibilidad()` es **de solo lectura y no usa el
modelo**: abre una conexión, lee la fila del corpus y comprueba firma y dimensión,
y sondea `rag_documento` y `rag_fragmento`. Un corpus vacío con infraestructura
válida está **disponible**. Falla con `RagUnavailableError` si la DB, la extensión,
las migraciones, la firma o la dimensión no permiten consultar. No equivale a que
el modelo esté preparado: la API combina ambas comprobaciones.

### 8.4 Concurrencia

| Operación | Comportamiento integrado |
|---|---|
| Preparaciones simultáneas | Un solo intento activo; los demás consumidores comparten resultado o fallo |
| Preparación fallida del encoder | No publica estado parcial; una llamada explícita posterior puede iniciar otro intento |
| API fallida | Ningún GET reintenta la fábrica; corregir configuración y reiniciar el proceso |
| Cancelación del await | No detiene el hilo de carga; el cierre observa la tarea antes de liberar recursos |
| Comprobaciones simultáneas | Una conexión de lectura por llamada, sin codificación ni resultado cacheado |

Cada preparación pendiente ocupa un hilo del executor. La API inicia una sola tarea
por lifespan; el modelo y sus locks pertenecen a ese proceso.

### 8.5 CPU e inicialización por proceso

Solo CPU (`device="cpu"`, `RAG_CPU_THREADS`). El modelo vive en la memoria de cada
proceso y **no se comparte** entre procesos: "frío" significa sin modelo residente
en ese proceso, aunque los archivos estén en la caché del sistema. El diseño de S2
asume un worker de CPU. Según ese diseño, reiniciar el proceso es la vía de
recuperación de un modelo fallido, y una DB caída se recupera sin recargar el modelo
ya residente. Además de las pruebas aisladas de H2, la aceptación integrada interrumpe solo
su DB temporal y comprueba recuperación sin recarga, con contadores por PID.

### 8.6 CLI y API

| | CLI | API (backend) |
|---|---|---|
| Instancia | `crear_retriever()` en cada invocación | una por lifespan, gestionada por `app.state.documental` |
| Carga del modelo | cada invocación, en su primera codificación | preparación en segundo plano al arrancar; manifiesto verificado y vector técnico real antes de servir búsquedas |
| Errores | JSON con salida 2 o 3 | 422 por entrada, 503 por DB o modelo, esquema `Error` |
| Disponibilidad | no aplica | `GET /api/v1/documentos/disponibilidad`: 200 disponible; 503 preparando/fallido o almacenamiento incompatible |

La CLI y el evaluador conservan la carga diferida y no exigen `preparar()`.

## 9. Pruebas

Desde la raíz del repositorio:

```bash
uv run --no-sync ruff check tecnologia
uv run --no-sync ruff format --check tecnologia
uv run --no-sync pytest tecnologia/rag/tests -m 'not postgres and not real_model' -q
```
```powershell
uv run --no-sync ruff check tecnologia
uv run --no-sync ruff format --check tecnologia
uv run --no-sync pytest tecnologia/rag/tests -m "not postgres and not real_model" -q
```

Con servicios reales (el CI los ejecuta en cada PR; estos comandos locales no se
ejecutaron al escribir este documento): una base de pruebas PostgreSQL 16 con
pgvector cuyo nombre **termine en `_test`** y el manifiesto verificado. Cada prueba
crea su esquema `henry_test_<uuid>` y lo elimina al terminar; si falta una variable,
la prueba **falla** (no se omite).

```bash
export RAG_TEST_DATABASE_URL='postgresql+psycopg://USUARIO:CLAVE_LOCAL@127.0.0.1:PUERTO/BASE_test'
export RAG_TEST_MODEL_MANIFEST="$RAG_MODEL_MANIFEST"
uv run --no-sync pytest tecnologia/rag/tests -m 'postgres and not real_model' -q
uv run --no-sync pytest tecnologia/rag/tests -m real_model -q
```
```powershell
$env:RAG_TEST_DATABASE_URL = 'postgresql+psycopg://USUARIO:CLAVE_LOCAL@127.0.0.1:PUERTO/BASE_test'
$env:RAG_TEST_MODEL_MANIFEST = $env:RAG_MODEL_MANIFEST
uv run --no-sync pytest tecnologia/rag/tests -m "postgres and not real_model" -q
uv run --no-sync pytest tecnologia/rag/tests -m real_model -q
```

La suite completa con bases temporales propias es
`uv run --no-sync python -m tecnologia.infra.test_python`; requiere
`WILLAKUY_TEST_ADMIN_URL` y `RAG_TEST_MODEL_MANIFEST` (la opción `--without-model`
es una comprobación parcial, no acepta RAG real). Ver la
[guía](../../docs/00-gestion/arranque-s1.md). El job `integration` del CI ejecuta
este runner en modo completo con una base `pgvector/pgvector:0.8.1-pg16` (digest
fijado en el workflow) y el modelo descargado y verificado en un paso previo.

| Archivo | Qué cubre |
|---|---|
| `test_model_artifacts.py` | manifiesto, descarga, vectores inválidos; disponibilidad integrada con conexión simulada |
| `test_pdf_engine.py` | extracción, fragmentos, CLI y contrato sin DB |
| `test_postgres_engine.py` (`postgres`) | persistencia, versiones, firma; disponibilidad integrada |
| `test_real_engine.py` (`postgres`, `real_model`) | E5 y PostgreSQL reales; reutilización del modelo |
| `test_preparacion_engine.py` (H1 integrada) | preparación: barreras de concurrencia, contadores de carga, fallos sembrados, identidad del modelo |

El evaluador de recuperación (casos, `hit@5`, citas) es de otro integrante y se
documenta en [su README](tests/evaluation/README.md).

## 10. Resolución de problemas

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| CLI: `SERVICIO_NO_DISPONIBLE`, salida 3 | falta `DATABASE_URL` o `RAG_MODEL_MANIFEST`, manifiesto ausente o alterado, DB inaccesible, migraciones sin aplicar, o firma del modelo distinta de la del corpus | revisar variables y ruta; volver a descargar el modelo en un directorio nuevo; comprobar el puerto de la DB (sección 5) y las migraciones |
| El mensaje no indica cuál de ellas | los mensajes son fijos a propósito | probar `extraer` (no usa DB) y la conexión a la DB por separado |
| `ENTRADA_INVALIDA`, salida 2 | PDF cifrado o sin texto, fuente no HTTP(S) o con credenciales, `--limite` fuera de 1 a 5 | corregir la entrada; no hay OCR |
| `resultados: []` con salida 0 | corpus vacío o consulta sin documentos activos | no es un error; ingestar el PDF |
| «El modelo de consulta no coincide con el índice» | el corpus se indexó con otro modelo o firma | usar otro `RAG_CORPUS`; no borrar tablas |
| La primera ejecución es lenta | carga del modelo y verificación del manifiesto en ese proceso | CLI: esperar la carga diferida; API: esperar disponibilidad antes de buscar (sección 8.6) |
| Windows: JSON con acentos ilegible al redirigir | codificación de la consola (cp1252) | definir `PYTHONUTF8=1` (`$env:PYTHONUTF8 = '1'`) |
| Dimensión o longitud incompatible | modelo distinto del perfil | usar la revisión de `model.json` |

## 11. Límites

- Solo PDFs con texto extraíble; sin OCR; corpus institucional sujeto a autorización.
- La recuperación integrada no genera respuestas; la generación de S3 no está integrada (sección 12).
- Un único corpus por consulta; sin caché del modelo entre procesos.
- La aceptación usa un corpus sintético de tres páginas. Su éxito no acredita calidad
  general, corpus institucional autorizado ni un despliegue de producción.

Estado de la integración: [S2 cerrado técnicamente](../../docs/00-gestion/cierre-s2.md), con evidencia y límites documentados.

## 12. S3 H2: respuesta documental (en construcción, no integrada)

Trabajo de Henry en la rama `feat/s3-h1-h3-generacion-local`. **No está listo para integrar**
y no cambia el comportamiento de la API, la CLI ni la recuperación. Contexto y propuesta de
proveedor (sin aprobar por el equipo): [`propuesta-h1-beatapi.md`](../../docs/00-gestion/propuesta-h1-beatapi.md).

| Módulo | Contenido |
|---|---|
| `respuestas/modelos.py` | Validación estricta de la propuesta y forma de la respuesta |
| `respuestas/evidencias.py` | Consulta normalizada, deduplicación, IDs `F1…F5` y fuentes del servidor |
| `prompts/contexto.py` | Presupuesto de 6000 B UTF-8; retira fragmentos completos del final |
| `respuestas/servicio.py` | `ServicioRespuesta(retriever, generador)` y el núcleo `generar_desde_fuentes`: una llamada, sin reintentos |
| `respuestas/adaptador.py` | `ServicioGeneracion`: frontera del backend (J2), `responder(consulta, fuentes) -> dict` y `cerrar()` |
| `respuestas/fabrica.py` | `crear_servicio_generacion()`: fábrica sin argumentos desde `WILLAKUY_LLM_*` (propuesta) |
| `respuestas/errores.py` | `GeneracionError` con motivo interno y mensaje fijo; `GeneracionAgotada` (también `TimeoutError`) |
| `llm/cliente.py` | Transporte chat-completions con plazo total de 20 s (no integrable) |
| `llm/perfil.json` | Perfil borrador `propuesto`; ningún código lo carga |

Importe los submódulos (`willakuy_rag.respuestas.servicio`, etc.); `respuestas/__init__.py` no
reexporta para evitar un ciclo con `prompts`. El cupo único y el plazo de operación de 25 s
corresponden al backend (J2).

**Frontera con el backend (J1/J2).** El [contrato J1](../../docs/api/respuesta-documental-interface.md)
fija el HTTP; la composición del [PR #28](https://github.com/WillimasRusbelths/WILLAKUY/pull/28) (borrador, aún
no en `main`) recupera, deduplica y numera las fuentes y espera un servicio con
`async responder(consulta, fuentes: list[dict]) -> dict` y `async cerrar()`. `ServicioGeneracion`
cumple esa forma: valida que `fuentes` tenga exactamente las siete claves de `FuenteRespuesta`
(IDs `F1…F5` únicos, versión SHA-256, página ≥ 1, URL HTTP(S)), hace como máximo una llamada y
devuelve solo las fuentes citadas, copiadas del mapa recibido. Mapeo hacia el backend, que
trata cualquier excepción como 503 salvo `TimeoutError` (504):

| Situación | Excepción | HTTP del backend |
|---|---|---|
| Abstención válida o recuperación vacía | (retorno `sin_evidencia`) | 200 |
| Plazo agotado del proveedor | `GeneracionAgotada` | 504 |
| 429/401/5xx del proveedor, conexión, formato, cita inválida, contexto excedido, entradas inválidas | `GeneracionError` | 503 |

Un 429 **del proveedor** se trata como fallo del LLM (503), distinto del 429 `GENERACION_OCUPADA` del
cupo del backend: es una lectura de J1 que Juanjo debe confirmar. La fábrica no tiene valores por
defecto: sin `WILLAKUY_LLM_BASE_URL`, `WILLAKUY_LLM_MODEL` y `WILLAKUY_LLM_API_KEY` falla
(el backend deja la generación deshabilitada) y nunca registra valores.

**Bloqueos para integrar.** (1) `httpx` no está declarado como dependencia runtime de este
paquete: Juanjo debe declararlo y reconciliar `uv.lock`; este cambio no toca ni `pyproject.toml`
ni el lockfile (propuesta exacta en [la entrega](../../docs/00-gestion/entrega-henry-s3.md)).
(2) El PR #28 sigue en borrador y no está en `main`; el nombre de la fábrica y las variables son
propuestas. (3) Falta la prueba con BeatAPI real sobre el recuperador real (necesita la clave; ver la entrega). (4) Falta la aprobación del equipo del cambio de proveedor.

**Pruebas.** `tests/test_respuestas_{validacion,servicio,cliente,adaptador}.py` no necesitan PostgreSQL
ni E5. Usan dobles identificados como solo para tests (retriever, generador y
`httpx.MockTransport`) y verifican estructura, orquestación, límites y manejo de errores; **no
acreditan respaldo semántico, compatibilidad con ningún proveedor ni aceptación del sprint**.
Se ejecutan **desde la raíz del repositorio** (su `pyproject.toml` fija `testpaths` y
`--import-mode=importlib`). `test_respuestas_cliente.py` importa `httpx` y **falla al
recolectar si falta**, a propósito: no se omite en silencio.

```bash
uv run --no-sync pytest tecnologia/rag/tests/test_respuestas_validacion.py \
  tecnologia/rag/tests/test_respuestas_servicio.py tecnologia/rag/tests/test_respuestas_cliente.py \
  tecnologia/rag/tests/test_respuestas_adaptador.py -q
```

Con el workspace sincronizado (`uv sync`, grupo `dev` de la raíz) `httpx==0.28.1` ya está.
Si el entorno solo tiene este paquete (como `tecnologia/rag/.venv` en la máquina de Henry,
sin `httpx`), una instalación **temporal, fuera del repositorio y sin tocar `uv.lock` ni ese
entorno** es:

```bash
uv pip install --python tecnologia/rag/.venv/Scripts/python.exe \
  --target "$TMP/httpx_pkg" "httpx==0.28.1"   # versión fijada por el lock raíz; TLS verificado
PYTHONPATH="$TMP/httpx_pkg" tecnologia/rag/.venv/Scripts/python.exe -m pytest \
  tecnologia/rag/tests/test_respuestas_validacion.py \
  tecnologia/rag/tests/test_respuestas_servicio.py \
  tecnologia/rag/tests/test_respuestas_cliente.py \
  tecnologia/rag/tests/test_respuestas_adaptador.py -q
```

(`$TMP` es un directorio desechable fuera del repositorio; esta dependencia temporal no
sustituye la declaración runtime que debe coordinar Juanjo.) Esta suite **no** usa
PostgreSQL, E5 ni BeatAPI: el `Retriever` real se ejercita con el almacén y el codificador
sustituidos por dobles. Las 24 pruebas con PostgreSQL y modelo real (`-m 'postgres or real_model'`) se ejecutaron el
2026-11-10 en una base propia y pasaron; el detalle está en la entrega.

**Prueba real acotada (opcional, manual).** `tests/smoke_beatapi.py` (no lo recoge pytest) usa
el cliente y el servicio reales con un retriever de fragmentos **sintéticos**: un caso positivo
con cita y un negativo que exige abstención, una llamada por caso, sin reintentos, y se
detiene si el proveedor limita. Necesita `BEATAPI_API_KEY` en el entorno de la terminal (se lee
solo de ahí; no se imprime ni se escribe) y escribe un JSON en `.artifacts/s3/henry/`
(ignorado por git) con modelo devuelto, resultado, `finish_reason`, tokens y tiempos.
Con `--recuperador real` usa E5 + PostgreSQL/pgvector (base propia `*_test` migrada, `RAG_TEST_DATABASE_URL`
y `RAG_TEST_MODEL_MANIFEST`) sobre el PDF sintético. No es aceptación semántica ni cierre de H2/H3.

```bash
PYTHONPATH="$TMP/httpx_pkg" tecnologia/rag/.venv/Scripts/python.exe tecnologia/rag/tests/smoke_beatapi.py
```

Sin la variable termina con código 2 y no hace ninguna llamada. El cliente devuelve además
`finish_reason`, tokens y `reasoning_tokens` si el proveedor los informa; ante un rechazo
(`length`, JSON ilegible) esos metadatos viajan en `GeneracionError.metadatos`.
