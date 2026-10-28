# Evidencia EL1, EL2 y EL3 — 2026-10-28

Responsable: Elio. Alcance: casos/evaluador/requisitos. Fuentes de partida:
`main` en `612dddb35487fdb899c47f39bbef81e33e32121d` con H1/H2 ya integrados.
Reportes nuevos; los históricos de S1 no se regeneran ni modifican.

## Resultados verificados

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Evaluador antes de cambiar archivos | 30 pruebas aprobadas | `tests-base.txt` |
| Evaluador ampliado | 36 pruebas aprobadas | `tests-nueva.txt` |
| Base real cargada | 18 casos; evidencia 15/15; citas 54/54; cero incidencias | `base-real-cargado.json` / `.md` |
| Base real vacía | 18/18 listas vacías; cero incidencias | `base-real-vacio.json` / `.md` |
| Nueva real cargada | 19 casos; evidencia 15/15; citas 57/57; cero incidencias | `nueva-real-cargado.json` / `.md` |
| Nueva real vacía | 19/19 listas vacías; cero incidencias | `nueva-real-vacio.json` / `.md` |
| Comparación sobre 18 IDs comunes | 15/15 y 54/54 en ambas; RAG-019 aparte | `comparacion-real-cargado.json` / `.md` |
| Comparación vacía | 18/18 comunes en ambas, añadido 1/1 | `comparacion-real-vacio.json` / `.md` |
| Módulo RAG completo, incluyendo H2 | 125 pruebas y 55 subcasos aprobados; cero omisiones | `pytest-rag-real.txt` / `.xml` |

`base-doble-*.json` / `.md` son únicamente comprobaciones del evaluador con dobles
antes de los cambios. No se usan como resultados del motor real. Las excepciones,
timeout y citas erróneas se siembran en tests identificados como tales.

## Identidades y entorno

- Python 3.12.14, dependencias del `uv.lock` vigente instaladas con
  `uv sync --locked --all-packages --group acceptance`; no se cambia el lockfile.
- PostgreSQL nativo 16.15 y pgvector 0.6.0, de paquetes Ubuntu verificados;
  escucha solo en loopback, autenticación TCP SCRAM y DB de pruebas propias.
  No es el contenedor Compose ni el entorno integrado de Jhonathan.
- El runtime tiene un namespace con un único UID mapeado (0). Se usó un adaptador
  local de la primera consulta `geteuid` para el arranque de PostgreSQL en ese
  namespace. No modifica PostgreSQL, consultas, extensión, recuperación ni el
  motor del proyecto; no se presenta como configuración de despliegue.
- Base/nueva usan las mismas dos DB migradas, una con un documento y otra vacía;
  el número de documentos se comprobó antes de cada reporte. La ingesta produjo
  tres fragmentos. Para el contraste H2 se creó otro cluster temporal bajo `/tmp`
  y una DB vacía propia, evitando que tablas públicas del corpus de evaluación
  interfieran con las pruebas de ausencia de esquema. Se eliminó solo esa DB.
- E5 CPU real: `intfloat/multilingual-e5-small`, revisión
  `614241f622f53c4eeff9890bdc4f31cfecc418b3`, dimensión 384 y normalización activa.
  Firma: `239de4605d71068aa8f0655d8806be24a88c65d9cdc1755e69da402bca8dc777`.
  Manifiesto y hashes de artefactos: `modelo-verificado.json`; no se suben pesos.
- PDF SHA-256: `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`.
- Dataset base: `c126b3c91ef81e347ffd623b4a687cd24118513961695f3d034c8a9f8b811e86`
  (`dataset-base.json`). Dataset nuevo:
  `09e5e06f54a4f892a344fef8080f9ced1d57be87ed0c997de9b5a4994dd1bc4c`.

Los metadatos `base-metadata-real.json` / `nueva-metadata-real.json` conservan
versión DB, identidad del modelo y hashes de fuentes. `codigo_revision` identifica
la base remota; `working_tree_dirty` distingue la medición nueva y los hashes
identifican sus archivos todavía sin commit al medir. Las fuentes RAG de producción
son idénticas en ambas. La advertencia RAG-013 ya estaba en la base; los 18 casos
se comprobaron iguales objeto por objeto. Solo se añade RAG-019.

## Comandos ejecutados y reproducción

Desde la raíz del repositorio:

```bash
uv sync --locked --all-packages --group acceptance
uv run --no-sync willakuy-rag descargar-modelo --destino /ruta/propia/e5
uv run --no-sync python -m unittest discover -s tecnologia/rag/tests/evaluation -p 'test_*.py' -v
uv run --no-sync ruff check tecnologia/rag/tests/evaluation
uv run --no-sync ruff format --check tecnologia/rag/tests/evaluation
```

Con `DATABASE_URL` de cada DB propia y `RAG_MODEL_MANIFEST` verificado en el
entorno (no imprimirlos ni incluir secretos), se aplicaron a ambas:

```bash
uv run --no-sync python -m alembic -c tecnologia/backend/alembic.ini upgrade head
```

Solo con la DB cargada seleccionada se ejecutó:

```bash
uv run --no-sync willakuy-rag ingerir tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf \
  --documento-id doc-demo-001 --titulo 'Convocatoria sintética de prueba' \
  --fuente-url https://example.org/fixtures/convocatoria-sintetica.pdf
```

Las cuatro invocaciones exactas del evaluador y resultados de migraciones,
versión de extensión y recuento documental están en `base-comandos-reales.json`
y `nueva-comandos-reales.json`. Seleccionar la DB correspondiente antes de cada
CLI; `RAG_CORPUS=elio_s2` fue igual entre estados y fases. No hay ingesta adicional
entre base y nueva. El [README del evaluador](../../../tecnologia/rag/tests/evaluation/README.md)
describe el comparador y cómo conservar la línea base antes de modificar archivos.

Para volver a ejecutar la suite base después de aplicar este cambio, copiar
`dataset-base.json` como `evaluacion.json` a una carpeta temporal propia junto con
`api.json` y el PDF de `tecnologia/rag/tests/fixtures/`. Usar `--casos` con ese
archivo y nuevos metadatos/rutas de salida. El proveedor real no depende de las
anotaciones de los casos; no usar los dobles oraculares para esta repetición.

El contraste H2 se ejecutó con `RAG_TEST_DATABASE_URL` de una tercera DB temporal
vacía y `RAG_TEST_MODEL_MANIFEST` del modelo verificado:

```bash
uv run --no-sync pytest tecnologia/rag/tests -q --junitxml=.artifacts/s2/evaluacion/pytest-rag-real.xml
```

La disponibilidad de este entorno no recupera ni valida otra computadora. Este
trabajo no ejecuta el navegador/Flutter ni la aceptación fría I3. Corpus
institucional y generación siguen pendientes del alcance correspondiente.
