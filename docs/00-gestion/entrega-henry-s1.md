# Entrega de Henry — S1-04

> Registro histórico de la entrega independiente. El estado integrado, revisiones
> y resultados definitivos están en [el cierre de S1](../00-gestion/cierre-s1.md).
> Para ejecutar el proyecto usa [la guía vigente](../00-gestion/arranque-s1.md).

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
| Pruebas de aceptación E5 + DB | 2 bloqueadas: falta descargar el modelo |

Las 8 pruebas de DB usan vectores controlados **solo en tests**: verifican
transacciones, versiones, citas, incompatibilidad y contrato, no calidad semántica.
Las pruebas reales fallan explícitamente si falta el manifiesto; no se omiten ni
se sustituyen por vectores inventados. No se declara cerrada la entrega de Henry.

La red del entorno cloud denegó el acceso a Hugging Face con CONNECT 403. Se
guardaron los dominios requeridos en la configuración del entorno; guardar el
borrador no activa esa red. Debe revisarse, guardarse y publicarse el entorno,
reintentarse la descarga y ejecutarse la aceptación antes de completar 4.2–4.4.
No se dispone todavía de una revisión real verificada para registrar en Git.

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

## Modelo real: paso pendiente de red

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
para reproducirlo en otra máquina. No usar literalmente ese marcador. Un destino
ya verificado se reutiliza sin red; otra revisión requiere otro directorio. La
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

Jonathan puede usar los comandos unitarios y PostgreSQL en jobs separados; el job
de aceptación real debe descargar/verificar una revisión fija del modelo, definir
ambas variables de pruebas y ejecutar `-m real_model`. La falta de modelo o DB
debe fallar el job. `pytest` sin filtro solicita también la aceptación completa.
Hay comandos separados para distinguir capacidades; ninguna suite parcial cierra
las tareas que exigen recuperación con modelo real.
