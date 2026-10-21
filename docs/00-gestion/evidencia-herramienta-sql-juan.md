# Evidencia — herramienta interna SQL de Juan

Cambio SDD: `herramienta-sql-asistente`. Rama: `codex/herramienta-sql-asistente`.
Base: `c57fe26`; implementación: `3d9c9cf013eb995a2d861b053e4e447f5389f604`.
Entrega: [PR #9](https://github.com/WillimasRusbelths/WILLAKUY/pull/9).
Conformidad de Henry y Jonathan comunicada por Juan Josué en el chat.

## Construcción independiente

- Contrato/modelos estrictos de tres operaciones; unión tipada de éxito/error.
- Configuración propia y deshabilitada por defecto, sin modificar Settings HTTP.
- Fachada Python asíncrona que reutiliza plazas y schemas de S1.
- Sesión/transacción propia en un hilo: PostgreSQL read-only y statement_timeout
  local parametrizado; mensajes de error fijos y UUID generado por llamada.
- Nuevos tests PostgreSQL en DB temporal propia mediante helper existente, sin
  cambiar runner, Compose, migraciones, rutas HTTP, motor RAG ni casos de Elio.

Contrato y comandos: `docs/api/asistente-sql-interface.md`.

## Comprobaciones locales ejecutadas

Python 3.12.0 y uv 0.11.7, dependencias fijadas por el `uv.lock` del workspace.
Instalación selectiva del backend: `uv sync --locked --package willakuy-backend
--group dev --python <ruta-python-3.12> --cache-dir tecnologia/backend/.local-tests/uv-cache`.
No se alteró el lockfile ni se instalaron dependencias globales del producto.

- Tests iniciales de contrato/configuración: 55 aprobados.
- `python -m pytest tecnologia/backend/tests -m 'not postgres' -q`:
  **106 aprobados, 25 deseleccionados** por el filtro explícito.
- Advertencia existente de Starlette/TestClient por httpx: visible, no ocultada.
- Ruff comprueba el código del backend y su formato; ver resultado final en PR.

No hay Docker/PostgreSQL 16 en este equipo. Las pruebas locales anteriores no
acreditan aceptación SQL ni se sustituyeron por PostgreSQL 18. La aceptación
exigida se ejecutó en la CI remota del repositorio, descrita abajo.

## Aceptación remota ejecutada

[CI del código de esta entrega: ejecución 39541335491](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/39541335491).
Jobs `specs` e `integration`: **success**. La ejecución corresponde al commit
`3d9c9cf013eb995a2d861b053e4e447f5389f604`; los cambios posteriores que registran
esta evidencia y casillas son exclusivamente documentales.

- PostgreSQL real de CI: imagen fijada `pgvector/pgvector:0.8.1-pg16` por digest
  del workflow existente. El helper exige versión 16, y el fixture comprueba
  extensión vector y aplica Alembic desde DB vacía.
- Python: **206 aprobados y 45 subcasos aprobados**, sin omisiones. El log
  registra `206 passed, 1 warning, 45 subtests passed in 21.84s`.
- Incluye los 16 casos PostgreSQL nuevos: controles de transacción, escritura
  bloqueada sin modificaciones, timeout real por pg_sleep, rollback/recuperación,
  DB caída/reintento, sesiones concurrentes y tres operaciones sobre plazas SQL.
- Contrato HTTP existente, fuentes, privacidad, vigencia, filtros y paginación
  comprobados junto a la herramienta, sin nuevas rutas ni cambios de schemas HTTP.
- Modelo E5 real y suites previas del motor/evaluador también ejecutados por CI,
  sin sustituirlos por dobles para esta entrega.
- Flutter: **19 pruebas aprobadas**, análisis y build correctos.
- Recorridos completos con navegador y servicios reales: aprobados.
- Construcción de imagen API y validación Compose: aprobadas.
- OpenSpec 1.14.1 estricto, instalación fijada y Ruff: aprobados.

No se modificaron el runner, el workflow ni los tests de otros integrantes para
obtener este resultado. Los tests nuevos crean y eliminan exclusivamente su propia
DB temporal. Ninguna de estas comprobaciones acredita generación conversacional.

## Trazabilidad de escenarios

| Comportamiento especificado | Pruebas que lo comprueban |
|---|---|
| Operaciones cerradas, tipos y límites | test_asistente_sql_contrato.py: solicitudes, campos extra, página/UGEL/ID y modelos excluyentes |
| Configuración propia y deshabilitación | test_asistente_sql_contrato.py: settings; test_asistente_sql.py: cero conexiones y configuración al construir |
| SQL, fuente, catálogos, orden y páginas | test_asistente_sql_postgres.py: tres operaciones, filtros, catálogo privado, paginación y equivalencia HTTP |
| Privacidad y vigencia | test_asistente_sql_postgres.py: detalle privado/inexistente y estados históricos bajo reloj fijo |
| Solo lectura, timeout y recuperación | test_asistente_sql_postgres.py: SHOW de controles, escritura bloqueada, pg_sleep cancelado y conexión posterior |
| Errores, UUID y concurrencia | test_asistente_sql.py: DB inaccesible/UUID; test_asistente_sql_postgres.py: caída real, fallo inesperado y sesiones simultáneas |
| Compatibilidad HTTP | Suite existente test_contrato.py y comparación de tres respuestas con la herramienta |

## Revisión y cierre

Las tareas 1.1–3.1 tienen implementación, documentación y evidencia local/remota.
Juan Josué comunicó en este chat: «Henry/Jonathan estan de acuerdo».
Se registra esa comunicación como conformidad de los revisores previstos,
Henry para contrato/composición/errores y Jonathan para operación/entorno.
No se comunicaron observaciones pendientes ni detalles de su revisión.
El registro procede de Juan; no constituye firmas, comentarios directos de los
revisores ni revisiones formales APPROVED en GitHub.

Con esta confirmación se completa la tarea 3.2: **7 de 7 tareas completadas**.
La [CI del commit documental d8ce562](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/39542040037)
también terminó con éxito. Este registro de conformidad solo cambia documentación.
El PR quedó integrado y el archivo SDD se registra a continuación. La conexión
del grafo del asistente corresponde a otro cambio de Henry.

## Cierre documental — 2026-10-21 (America/Lima)

Comprobado para este cierre: el PR #9 se integró el 2026-10-21 a las 07:25:35
de Lima mediante `35101843b9fe02cd54c58561fbc03cd99808f263`.
Tras `git fetch origin`, `main` y `origin/main` coincidían y el árbol estaba limpio.
El cierre se prepara en `chore/cierre-herramienta-sql-asistente`, sin commit,
push ni merge durante esta operación documental.

OpenSpec 1.14.1 confirmó los cuatro artefactos completos y las **7/7 tareas**.
Se contrastaron con el código y las pruebas, sin modificar sus casillas:

| Tareas | Implementación y evidencia contrastadas |
|---|---|
| 1.1–1.2 | `asistente_sql_schemas.py`, `config.py`, contrato interno, `.env.example` y README del backend; modelos y configuración comprobados por `test_asistente_sql_contrato.py` |
| 2.1–2.3 | `asistente_sql.py` reutiliza `plazas.py`, valida antes de conectar, usa sesión propia/read-only/timeout local y devuelve errores fijos con UUID; tests unitarios y 16 casos PostgreSQL de `test_asistente_sql_postgres.py` |
| 3.1 | El diff del PR conserva runner, workflow, migraciones, OpenAPI y motor RAG; la CI existente descubre las nuevas pruebas y ejecuta la regresión completa |
| 3.2 | PR integrado, contrato/documentación y conformidad comunicada por Juan; la API de GitHub no registra revisiones formales, por lo que no se atribuye un APPROVED a Henry/Jonathan |

La capacidad se consolidó en
[`openspec/specs/consulta-sql-asistente/spec.md`](../../openspec/specs/consulta-sql-asistente/spec.md),
con el propósito y los **7 requisitos / 19 escenarios** del delta, sin cambios de
comportamiento. El cambio completo, incluida `.openspec.yaml`, se conserva en
[`openspec/changes/archive/2026-10-21-herramienta-sql-asistente/`](../../openspec/changes/archive/2026-10-21-herramienta-sql-asistente/).
Los artefactos archivados mantienen su contenido de entrega; S1 no se reabre.

### CI existente consultada para el cierre

La API de GitHub confirmó `success` en la CI del código citada arriba, en la
[CI del head final del PR](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/39543596359)
y en la [CI de main tras el merge](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/39599493179).
En esta última, los jobs `specs` e `integration` y sus pasos de Python/DB/modelo,
Flutter, navegador, imagen API y Compose finalizaron correctamente. Es evidencia
remota existente, no una nueva ejecución local ni una CI de este cierre documental.

### Comprobaciones locales nuevas del cierre

- `uv run --no-sync pytest tecnologia/backend/tests -m 'not postgres' -q`:
  **106 aprobadas, 25 deseleccionadas**. Advertencias de deprecación existente
  Starlette/httpx y permisos de caché de pytest; ninguna prueba falló.
- `uv run --no-sync ruff check tecnologia/backend` y
  `uv run --no-sync ruff format --check tecnologia/backend`: **aprobados**;
  22 archivos con formato correcto.
- `uv run --no-sync pytest tecnologia/backend/tests/test_asistente_sql_postgres.py -q`:
  **bloqueada por entorno**, 16 errores de preparación por `ConnectionTimeout`
  al PostgreSQL local de pruebas en `127.0.0.1:55432`. El reintento fuera del
  aislamiento de red, con `--tb=line -o cache_dir=.cache/pytest-cierre-sql`,
  produjo el mismo resultado. No se alcanzaron las aserciones ni se creó una DB
  temporal. No se presenta esta comprobación como aceptación SQL local aprobada.
- OpenSpec 1.14.1: `openspec validate --specs` aprobó las cinco capacidades tras
  consolidar. Después de archivar, `openspec list --json` no muestra cambios
  activos, `openspec doctor --json` indica raíz saludable y
  `openspec validate --all --strict --no-interactive` aprueba las cinco specs.
- `git diff --check`: **aprobado**. Los cinco archivos del cambio se trasladaron
  sin alterar bytes, incluida su metadata; el archivo histórico de S1 se conserva.

La aceptación SQL remota ya verificada satisface la evidencia del cambio; para
reproducirla aquí falta que responda el servidor local PostgreSQL 16/pgvector de
pruebas. El cierre no amplía el alcance a generación, grafo ni canal público.
