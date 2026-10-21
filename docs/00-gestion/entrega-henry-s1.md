# Entrega de Henry — S1-04 y evidencia complementaria

El motor RAG de S1-04 (tareas 4.1–4.4) está integrado y el primer sprint está
cerrado. El [PR #7](https://github.com/WillimasRusbelths/WILLAKUY/pull/7) añade
el reporte local posterior de Henry; la implementación ya se incorporó mediante
el [PR #5](https://github.com/WillimasRusbelths/WILLAKUY/pull/5).

## Estado integrado y arranque vigente

`willakuy_rag` extrae PDF por página, fragmenta texto, genera embeddings E5 CPU
y recupera evidencia desde pgvector con documento, versión, página y fuente.
S1 presenta fragmentos recuperados; la generación requiere un cambio posterior.

- [Guía de arranque](arranque-s1.md): workspace Python, único lockfile en la raíz,
  descarga verificada del modelo, Compose, migraciones y comandos actuales.
- [Acta de cierre](cierre-s1.md): 123 pruebas Python, 19 Flutter y aceptación
  integrada con API/DB/modelo reales; incluye los resultados del evaluador de Elio.
- [Revisión técnica delegada](revision-tecnica-s1.md): integración de backend,
  esquema RAG, infraestructura y cliente, realizada por Codex por encargo del usuario.
- La cadena Alembic `0001_plazas` → `0002_corpus_rag`, el backend y Compose
  ya están integrados. No son dependencias pendientes de esta entrega documental.
- Los requisitos vigentes están en `openspec/specs/`; el checklist completo está
  en `openspec/changes/archive/2026-10-19-sprint-01-base-plazas-rag/tasks.md`.
  S1 permanece archivado con 25/25 tareas.

## Evidencia local con modelo y DB reales


Resultados reportados por Henry para el 20/10/2026 (America/Lima), sobre el
commit `38c3162` en su equipo:
Windows 11, AMD Ryzen 7 5700U (CPU, sin GPU), Python 3.12.2, uv 0.13.1,
torch 2.8.0+cpu, sentence-transformers 5.1.1, transformers 4.57.1, Docker 29.2.1.
Henry indica que comprobó su entorno `.venv` contra el `uv.lock` de ese checkout
con `uv run --locked`. Esta sección conserva su reporte; no representa una nueva
ejecución en Windows realizada por Codex.

**Modelo.** Manifiesto fuera del repositorio
(`%LOCALAPPDATA%\Willakuy\models\e5\willakuy-model.json`):
`intfloat/multilingual-e5-small`, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, licencia MIT, 384 dimensiones,
pooling medio, normalización L2, prefijos `query: ` / `passage: `,
`model.safetensors` SHA-256
`1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477`.
El manifiesto verifica el SHA-256 de los nueve artefactos al cargar.

**DB.** Contenedor propio `willakuy-rag-test`, solo en `127.0.0.1:55435`, sin
volumen nombrado. Henry reporta PostgreSQL 16.12 con `vector` 0.8.1, usando
`pgvector/pgvector:0.8.1-pg16@sha256:33198da2828a14c30348d2ccb4750833d5ed9a44c88d840a0e523d7417120337`.
Esta ejecución local es independiente del Compose compartido, ya integrado en `main`.

**Pruebas históricas reportadas** (PowerShell; corresponden al checkout
`38c3162` con instalación aislada). Para ejecutar `main`, seguir la guía vigente
y el workspace/lockfile de la raíz, no estos comandos históricos:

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
generadas corresponden a un cambio posterior. En el checkout local `38c3162`
las métricas de Elio aún estaban pendientes; en `main` ya se ejecutaron con
proveedor real, corpus cargado y vacío: ver [reportes integrados](evidencia-s1/).

## Procedencia y continuidad

El reporte original de Henry se conserva en el commit
[`d36074f`](https://github.com/WillimasRusbelths/WILLAKUY/commit/d36074fa99d7052ec52e9daa0cfe11313797feab).
Sus datos de máquina, versiones, tiempos y puntuaciones se atribuyen a ese reporte;
la evidencia reproducible del sistema integrado está en el acta y los artefactos
versionados del cierre. No se incluyen pesos ni credenciales institucionales.

La conciliación mantiene archivado el checklist y actualiza las referencias de
estado. Para otra tarea, actualizar `main` y crear una rama nueva; las ramas de S1
no son ramas permanentes de cada integrante.
