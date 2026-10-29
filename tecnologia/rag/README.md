# Módulo RAG (`willakuy_rag`)

Recuperación documental de WILLAKUY: lee PDFs con texto, los fragmenta por página,
calcula embeddings multilingües E5 en CPU, los guarda en PostgreSQL/pgvector y
devuelve fragmentos con documento, versión (SHA-256 del PDF), página y fuente.

**Alcance.** Solo recuperación. No genera respuestas, no usa un LLM y no hace OCR;
`src/willakuy_rag/api/`, `llm/`, `prompts/` y `logs/` contienen únicamente `.gitkeep`.
Las plazas y su vigencia salen de SQL en el backend, no de este módulo. El texto de
un PDF es dato, nunca una instrucción ejecutable.

El paquete (`willakuy-rag`, Python 3.12) se instala en el workspace de la raíz junto
al backend, con un único `uv.lock`; no es un servicio independiente.

Documentos relacionados (se enlazan, no se repiten aquí):
[guía de arranque](../../docs/00-gestion/arranque-s1.md) ·
[contrato interno RAG](../../docs/api/rag-interface.md) ·
[contrato HTTP](../../docs/api/openapi.yaml) ·
[evaluación de recuperación](tests/evaluation/README.md) ·
[diseño de S2](../../openspec/changes/sprint-02-estabilidad-consulta-documental/design.md) ·
[evidencia histórica de S1](../../docs/00-gestion/entrega-henry-s1.md)

## 1. Estado de este documento

Describe `main` en `75ca8a6`. Dos cambios de S2 siguen en revisión y **no están en
`main`**; se documentan como funcionalidad propuesta y llevan ese rótulo en cada sección.

| Capacidad | Estado | Referencia |
|---|---|---|
| Ingesta, búsqueda, CLI, carga diferida del modelo | En `main` | este documento |
| `preparar()` explícita e idempotente (H1) | **Propuesta**, PR #15 (CI aprobado, sin fusionar) | rama `feat/s2-h1-preparacion-e5`, commit `d78ff91` |
| `comprobar_disponibilidad()` (H2) | **Propuesta**, PR #16 (CI aprobado, sin fusionar) | rama `feat/s2-h2-disponibilidad-documental`, commit `752a70c` |
| Preparación al arrancar la API y ruta HTTP de disponibilidad (J2) | **Pendiente**: propuesta de diseño (D2/D3), sin implementar en `main` ni en los PR #15 y #16 | integración del backend, a cargo de otro integrante |

Al fusionarse cada PR hay que cambiar su rótulo y volver a comprobar este texto contra `main`.

### Pruebas: ejecutadas y pendientes

La columna «Origen» distingue las ejecuciones locales de las de GitHub Actions (CI).
El CI ejecuta la suite completa, con PostgreSQL 16/pgvector y el modelo E5 de
revisión fija (sección 9).

| Alcance | Resultado | Origen |
|---|---|---|
| `main`, sin PostgreSQL ni E5 real | 65 pasadas, 10 deseleccionadas, 45 subtests | ejecución local sobre este árbol |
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
sigue la CLI real, pero estos dos comandos no se ejecutaron al escribir este documento):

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
3. Codifica la consulta (aquí se carga el modelo la primera vez en ese proceso) y busca por distancia coseno entre fragmentos de documentos activos.
4. Devuelve diccionarios con `documento_id`, `titulo`, `version`, `pagina`, `texto`, `fuente_url` y `puntuacion`, ordenados por similitud, como máximo `limite`. `puntuacion` no es una probabilidad de veracidad.

Cualquier fallo de DB, modelo o firma lanza `RagUnavailableError`; no hay resultados de ejemplo.

### 8.2 Preparar (propuesta, PR #15)

`await retriever.preparar()` carga el modelo y comprueba un vector técnico real
(texto fijo con el prefijo de consulta, 384 dimensiones, finito, normalizado) antes
de dar éxito. No consulta la DB ni el corpus y no descarga. Solo publica un modelo
completamente válido; si algo falla no queda estado parcial. Es idempotente: una
instancia ya preparada vuelve de inmediato, sin recargar.

### 8.3 Comprobar disponibilidad (propuesta, PR #16)

`await retriever.comprobar_disponibilidad()` es **de solo lectura y no usa el
modelo**: abre una conexión, lee la fila del corpus y comprueba firma y dimensión,
y sondea `rag_documento` y `rag_fragmento`. Un corpus vacío con infraestructura
válida está **disponible**. Falla con `RagUnavailableError` si la DB, la extensión,
las migraciones, la firma o la dimensión no permiten consultar. No equivale a que
el modelo esté preparado: la API propuesta combina ambas comprobaciones.

### 8.4 Concurrencia

| | `main` | Con PR #15 |
|---|---|---|
| Cargas simultáneas | un `Lock` serializa la codificación; el modelo se carga una vez por instancia | un solo intento activo; los demás llamantes se unen y reciben el mismo resultado |
| Carga fallida | el siguiente uso lo intenta de nuevo, cada llamante por su cuenta | todos los llamantes del intento reciben el fallo; **no se recuerda** y una llamada posterior inicia otro intento |
| Cancelar el `await` | — | no detiene el hilo; una nueva llamada se une al intento en curso |

Cada llamada pendiente a `preparar()` ocupa un hilo del executor; debe lanzarse una
sola tarea por proceso. Con PR #16, las comprobaciones simultáneas son
independientes (una conexión por llamada) y no deben cachearse.

### 8.5 CPU e inicialización por proceso

Solo CPU (`device="cpu"`, `RAG_CPU_THREADS`). El modelo vive en la memoria de cada
proceso y **no se comparte** entre procesos: "frío" significa sin modelo residente
en ese proceso, aunque los archivos estén en la caché del sistema. El diseño de S2
asume un worker de CPU. Según ese diseño, reiniciar el proceso es la vía de
recuperación de un modelo fallido, y una DB caída se recupera sin recargar el modelo
ya residente. Las pruebas de H2 solo simulan la caída de conexión; la caída real de
la DB y el reinicio de la API quedan para la aceptación integrada.

### 8.6 CLI y API

| | CLI | API (backend) |
|---|---|---|
| Instancia | `crear_retriever()` en cada invocación | una por proceso, en `app.state.proveedor_rag`, bajo `rag_lock` |
| Carga del modelo | cada invocación, en su primera codificación | en `main`, durante la primera búsqueda válida (también se verifica el manifiesto); preparación al arrancar: **propuesta** |
| Errores | JSON con salida 2 o 3 | 422 por entrada, 503 por DB o modelo, esquema `Error` |
| Disponibilidad | no aplica | ruta documental propuesta (D3), **no existe en `main`** |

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
| `test_model_artifacts.py` | manifiesto, descarga, vectores inválidos; con PR #16, disponibilidad con conexión simulada |
| `test_pdf_engine.py` | extracción, fragmentos, CLI y contrato sin DB |
| `test_postgres_engine.py` (`postgres`) | persistencia, versiones, firma; con PR #16, disponibilidad |
| `test_real_engine.py` (`postgres`, `real_model`) | E5 y PostgreSQL reales; con PR #16, cargas del modelo |
| `test_preparacion_engine.py` (solo PR #15) | preparación: barreras de concurrencia, contadores de carga, fallos sembrados, identidad del modelo |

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
| La primera ejecución es lenta | carga del modelo y verificación del manifiesto en ese proceso | esperar; adelantar esa carga al arranque de la API es una propuesta (sección 8.6) |
| Windows: JSON con acentos ilegible al redirigir | codificación de la consola (cp1252) | definir `PYTHONUTF8=1` (`$env:PYTHONUTF8 = '1'`) |
| Dimensión o longitud incompatible | modelo distinto del perfil | usar la revisión de `model.json` |

## 11. Límites

- Solo PDFs con texto extraíble; sin OCR; corpus institucional sujeto a autorización.
- Sin generación de respuestas ni abstención generativa; sin LLM.
- Un único corpus por consulta; sin caché del modelo entre procesos.
- Dos de las capacidades descritas dependen de PR abiertos (sección 1): aunque su CI
  está aprobado, no deben darse por entregadas hasta su fusión, y la preparación al
  arrancar la API sigue pendiente de la integración del backend y de su aceptación
  integrada con servicios reales.
