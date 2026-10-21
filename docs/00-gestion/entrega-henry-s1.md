# Entrega de Henry — S1-04

Rama: `feat/s1-rag-pdf`. Revisor: Juan Josué.
Cambio: `sprint-01-base-plazas-rag`, tareas 4.1–4.4.

## Estado comprobado

El paquete `willakuy_rag` implementa extracción PDF por página, fragmentación con
solapamiento, adaptador E5 CPU, persistencia pgvector y búsqueda asíncrona con
metadatos conforme a `docs/api/rag-interface.md`. No genera respuestas ni ejecuta
el texto de los documentos. No descarga PDFs desde su URL: esta identifica la fuente.

| Comprobación ejecutada | Resultado |
|---|---|
| Pruebas unitarias del motor y CLI | 35 aprobadas |
| Pruebas PostgreSQL 16.12 / pgvector 0.8.1 | 8 aprobadas |
| CLI `extraer` con el PDF sintético compartido | 3 páginas, texto y SHA-256 coincidentes |
| Alembic junto con `0001_plazas` de Juan | Upgrade desde cero, repetición, downgrade y nuevo upgrade correctos |
| API de Juan con la fábrica real sin modelo disponible | Salud 200; entrada inválida 422; búsqueda 503 |
| Pruebas de aceptación E5 real + PostgreSQL real (local, 20/10/2026) | 2 aprobadas |
| Suite completa `pytest tecnologia/rag/tests` (local, 20/10/2026) | 45 aprobadas, 0 omitidas; `ruff check` sin errores |

Las 8 pruebas de DB usan vectores controlados **solo en tests**: verifican
transacciones, versiones, citas, incompatibilidad y contrato, no calidad semántica.
Las pruebas reales fallan explícitamente si falta el manifiesto; no se omiten ni
se sustituyen por vectores inventados.

En el entorno cloud la descarga de Hugging Face falló (CONNECT 403). La
aceptación real se ejecutó después en el equipo local de Henry; ver
[Evidencia local con modelo y DB reales](#evidencia-local-con-modelo-y-db-reales).
La revisión de Juan y la integración por PR siguen pendientes.

## Instalación y extracción independientes

Desde la raíz del repositorio, Python 3.12 y uv 0.12.23:

```bash
git fetch origin
git switch feat/s1-rag-pdf
uv sync --project tecnologia/rag --locked --python 3.12
uv run --project tecnologia/rag willakuy-rag extraer \
  tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf \
  --documento-id doc-demo-001 \
  --titulo 'Convocatoria sintética de prueba' \
  --fuente-url https://example.org/fixtures/convocatoria-sintetica.pdf
uv run --project tecnologia/rag pytest tecnologia/rag/tests -m 'not postgres and not real_model' -q
```

La extracción no necesita DB ni modelo. PDF inválido, cifrado, sin texto o fuente
sin procedencia HTTP(S) válida producen un error de ingesta. No se realiza OCR.
Los chunks usan offsets del tokenizador y nunca cruzan páginas físicas, numeradas
desde 1. Configuración inicial: 256 tokens y 32 de solapamiento; máximo permitido
480, reservando espacio para prefijos y tokens especiales de E5.

## Modelo real

El candidato acordado es `intfloat/multilingual-e5-small`. El adaptador exige 384
dimensiones, CPU, pooling medio, normalización L2 y prefijos `query: ` / `passage: `.
La descarga exige licencia MIT en la ficha, resuelve una revisión SHA inmutable y
verifica los archivos contra sus hashes upstream antes de publicar el manifiesto.
El `uv.lock` fija las dependencias y usa PyTorch CPU en Linux.

Cuando esté habilitada la red, guardar el modelo **fuera del repositorio**:

```bash
uv run --project tecnologia/rag willakuy-rag descargar-modelo \
  --destino /workspace/.cache/willakuy/models/e5
export RAG_MODEL_MANIFEST=/workspace/.cache/willakuy/models/e5/willakuy-model.json
```

`willakuy-model.json` registra revisión, configuración y SHA-256 de los artefactos.
Conservar ese manifiesto como evidencia y usar `--revision SHA_REAL_VERIFICADO`
para reproducirlo en otra máquina. No usar literalmente ese marcador. La revisión
verificada en local es `614241f622f53c4eeff9890bdc4f31cfecc418b3`:

```bash
uv run --project tecnologia/rag willakuy-rag descargar-modelo \
  --destino <directorio-vacio-fuera-del-repo> \
  --revision 614241f622f53c4eeff9890bdc4f31cfecc418b3
```

Un destino ya verificado se reutiliza sin red; otra revisión requiere otro directorio. La
fábrica no descarga nada durante una petición. Si falta o se altera el modelo,
informa indisponibilidad. No subir los pesos ni cachés a Git.

## PostgreSQL y migraciones

Las pruebas se ejecutaron con la imagen
`pgvector/pgvector:0.8.1-pg16@sha256:33198da2828a14c30348d2ccb4750833d5ed9a44c88d840a0e523d7417120337`.
Jonathan incorpora la DB y su arranque al entorno compartido. Ejemplo local de
pruebas, con contraseña sintética y puerto limitado al equipo:

```bash
docker run -d --name willakuy-rag-test --memory=1g --cpus=2 \
  -e POSTGRES_DB=willakuy_rag_test -e POSTGRES_PASSWORD=willakuy-local-test \
  -p 127.0.0.1:55435:5432 \
  pgvector/pgvector:0.8.1-pg16@sha256:33198da2828a14c30348d2ccb4750833d5ed9a44c88d840a0e523d7417120337
export DATABASE_URL=postgresql+psycopg://postgres:willakuy-local-test@127.0.0.1:55435/willakuy_rag_test
export RAG_TEST_DATABASE_URL="$DATABASE_URL"
uv run --project tecnologia/rag pytest tecnologia/rag/tests -m 'postgres and not real_model' -q
```

Esperar `pg_isready` antes de probar. Si ya existe el contenedor propio, usar
`docker start` y conservar sus datos. Las pruebas exigen una DB terminada en
`_test`, crean un esquema por prueba y eliminan únicamente ese esquema.

Henry añade solo `tecnologia/backend/migrations/versions/0002_corpus_rag.py`, con
`down_revision = '0001_plazas'`. Crea `rag_corpus`, `rag_documento`, `rag_fragmento`
y la extensión vector; su downgrade conserva plazas y la extensión. El paquete
no crea tablas automáticamente al arrancar ni al consultar.

El archivo necesita integrarse con Alembic de Juan; esta rama no copia su backend.
La comprobación combinó archivos temporales del backend remoto `150e0fe`, sin
fusionarlo ni cambiar `main`. Tras integrar ambos módulos, instalar ambos paquetes
en el mismo entorno, aplicar `alembic upgrade head` desde `tecnologia/backend`
según su guía y configurar:

```bash
export WILLAKUY_RAG_FACTORY=willakuy_rag.retrieval:crear_retriever
export RAG_CORPUS=piloto
```

Juan debe actualizar la aserción de su prueba `tests/test_postgres.py` que espera
solo `plaza` / `alembic_version` y la revisión `0001_plazas`: la nueva cabeza
incluye también las tres tablas RAG. Coordinar igualmente el metadata/filtro de
Alembic antes de usar autogenerate para no proponer eliminarlas. Estos ajustes
de integración no se acreditan por comprobar las migraciones aisladamente.

## Ingesta, consulta y aceptación

Con el modelo verificado, DB migrada y las variables anteriores:

```bash
uv run --project tecnologia/rag willakuy-rag ingerir \
  tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf \
  --documento-id doc-demo-001 \
  --titulo 'Convocatoria sintética de prueba' \
  --fuente-url https://example.org/fixtures/convocatoria-sintetica.pdf
uv run --project tecnologia/rag willakuy-rag buscar \
  'Qué formulario se requiere para postular?' --limite 5
export RAG_TEST_MODEL_MANIFEST="$RAG_MODEL_MANIFEST"
uv run --project tecnologia/rag pytest tecnologia/rag/tests -m real_model -q
```

La aceptación comprueba embeddings reales normalizados y distintos, una página
esperada en top-5, citas, reingesta, corpus vacío y texto adversarial como datos.
No necesita claves LLM. Elio puede consumir directamente la fábrica anterior en
su evaluador, en modo real, conservando versión del corpus, revisión del código,
paquete, DB y modelo. Ejecutar el reporte cargado y el de corpus vacío en corpus
distintos; no vaciar un corpus utilizado por otros. Sus métricas quedan pendientes.

Una versión idéntica no duplica filas. Cambiar sus metadatos o fragmentación se
rechaza para conservar trazabilidad; requiere acordar una reindexación. Una nueva
versión se activa atómicamente y la anterior permanece histórica. Reingerir una
versión histórica no la reactiva. Cambiar de modelo requiere otro corpus y nueva
indexación; no mezcla firmas. La puntuación es similitud coseno, no probabilidad
ni umbral de abstención: una pregunta sin respuesta puede recuperar distractores.

## Evidencia local con modelo y DB reales

Ejecutado el 20/10/2026 sobre el commit `38c3162` en el equipo de Henry:
Windows 11, AMD Ryzen 7 5700U (CPU, sin GPU), Python 3.12.2, uv 0.13.1,
torch 2.8.0+cpu, sentence-transformers 5.1.1, transformers 4.57.1, Docker 29.2.1.
El entorno `.venv` se comprobó contra `uv.lock` con `uv run --locked`.

**Modelo.** Manifiesto fuera del repositorio
(`%LOCALAPPDATA%\Willakuy\models\e5\willakuy-model.json`):
`intfloat/multilingual-e5-small`, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, licencia MIT, 384 dimensiones,
pooling medio, normalización L2, prefijos `query: ` / `passage: `,
`model.safetensors` SHA-256
`1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477`.
El manifiesto verifica el SHA-256 de los nueve artefactos al cargar.

**DB.** Contenedor propio `willakuy-rag-test`, iniciado con el comando de la
sección anterior: imagen fijada por digest, solo en `127.0.0.1:55435`, sin
volumen nombrado. Resultado: PostgreSQL 16.12 con `vector` 0.8.1. No es el
Compose compartido; ese sigue a cargo de Jonathan (3.1).

**Pruebas** (PowerShell; en bash usar `export`):

```powershell
$env:RAG_TEST_DATABASE_URL='postgresql+psycopg://postgres:willakuy-local-test@127.0.0.1:55435/willakuy_rag_test'
$env:RAG_TEST_MODEL_MANIFEST="$env:LOCALAPPDATA\Willakuy\models\e5\willakuy-model.json"
uv run --project tecnologia/rag --locked pytest tecnologia/rag/tests -m "not postgres and not real_model" -q  # 35 passed
uv run --project tecnologia/rag --locked pytest tecnologia/rag/tests -m "postgres and not real_model" -q      # 8 passed
uv run --project tecnologia/rag --locked pytest tecnologia/rag/tests -m real_model -v                        # 2 passed (106 s)
uv run --project tecnologia/rag --locked pytest tecnologia/rag/tests -q                                     # 45 passed
uv run --project tecnologia/rag --locked ruff check tecnologia/rag                                          # All checks passed
```

Las dos pruebas `real_model` comprueban:

- vectores reales en CPU, 384 dimensiones, norma 1 y distintos entre textos;
- con E5 y PostgreSQL reales, corpus vacío → `[]`;
- primera ingesta `indexado` y segunda `existente`;
- la consulta del formulario devuelve la página 2 con "DEMO-A";
- el texto adversarial de la página 3 se devuelve como dato, sin llamadas a `os.system`.

**CLI con modelo real.** Se aplicó `0002_corpus_rag.upgrade()` en un esquema
aislado `henry_demo` de la DB `_test`, con el mismo mecanismo que `conftest.py`.
Después, con `DATABASE_URL=...willakuy_rag_test?options=-csearch_path%3Dhenry_demo%2Cpublic`
y `RAG_CORPUS=demo_henry`:

| Comando | Resultado |
|---|---|
| `ingerir` (1.ª vez) | `estado: indexado`, 3 páginas, 3 fragmentos, versión `504df529…ec53110` |
| `ingerir` (2.ª vez) | `estado: existente`; siguen 3 fragmentos |
| `buscar 'Qué formulario se requiere para postular?'` | 1.º: página 2 (DEMO-A), 0,8845; luego página 1 (0,8308) y página 3 (0,7897) |
| `buscar 'Qué dice el contenido adversarial?'` | 1.º: página 3 (0,8553), devuelta como texto; nada se ejecuta |
| `buscar` con `RAG_CORPUS` sin documentos | `resultados: []`, salida 0 |
| `buscar` con DB inaccesible | `SERVICIO_NO_DISPONIBLE`, salida 3, sin resultados inventados |

Todos los resultados incluyen `documento_id`, `titulo`, `version`, `pagina`,
`fuente_url` y `puntuacion`. El corpus registra la dimensión 384 y la firma del
modelo; la prueba de incompatibilidad está en las 8 pruebas de PostgreSQL.

**Límites frente a generación RAG.** S1 solo recupera fragmentos: no redacta
respuestas, no llama a ningún LLM y no aplica umbral de abstención. Los PDFs son
sintéticos (3 páginas). La puntuación es similitud coseno y no mide confianza:
una pregunta sin evidencia también recupera fragmentos (en el ejemplo, la página 3
obtiene 0,79 en una consulta ajena). La abstención y las citas en respuestas
generadas corresponden a un sprint posterior. Las métricas del evaluador de Elio
con este proveedor real siguen pendientes (1.4).

Jonathan puede usar los comandos unitarios y PostgreSQL en jobs separados; el job
de aceptación real debe descargar/verificar una revisión fija del modelo, definir
ambas variables de pruebas y ejecutar `-m real_model`. La falta de modelo o DB
debe fallar el job. `pytest` sin filtro solicita también la aceptación completa.
Hay comandos separados para distinguir capacidades; ninguna suite parcial cierra
las tareas que exigen recuperación con modelo real.
