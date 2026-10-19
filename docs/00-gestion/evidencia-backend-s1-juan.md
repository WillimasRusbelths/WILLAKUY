# Evidencia de implementación independiente — backend S1 de Juan

> Registro histórico de la entrega independiente. El estado integrado, revisiones
> y resultados definitivos están en [el cierre de S1](../00-gestion/cierre-s1.md).
> Para ejecutar el proyecto usa [la guía vigente](../00-gestion/arranque-s1.md).

Rama: `feat/s1-api-plazas`. Autor: Juan Josué, con asistencia de Codex.
Base de trabajo: `ae228e9` más cambios locales de esta entrega.
Williams: conformidad de la revisión de contratos comunicada por Juan en el chat.
Henry: revisión del backend, interfaz y migraciones documentales pendiente.
Este registro no acredita merge, CI remota, aceptación del equipo o aprobación DREA.

## Entrega

- Cinco endpoints del contrato S1 con validación y errores uniformes.
- SQLAlchemy/psycopg, salud real de DB y migración Alembic `0001_plazas`.
- CSV con validación, reporte, simulación, reingesta y transacción.
- Listado/paginación/filtro/detalle con privacidad y vigencia America/Lima.
- Adaptador RAG inyectable, validación de evidencia y rechazo de indisponibilidad
  sin fixtures de producción. La interfaz de Henry no fue reemplazada.
- Manifiesto, `uv.lock`, configuración de ejemplo y README reproducible.
- Diseño mínimo en `docs/02-arquitectura-software/backend-s1.md`.
- OpenAPI añade respuesta 422 a salud/catalogos por parámetros repetidos;
  completa una regla global existente sin cambiar campos de respuestas.

## Entorno usado

Windows, Python 3.12.0, uv 0.11.7. Dependencias exactas y hashes en `uv.lock`:
FastAPI 0.143.3, SQLAlchemy 2.0.55, psycopg 3.3.6, Alembic 1.20.0,
Pydantic 2.14.1, pytest 9.1.1. Descarga desde PyPI con TLS normal.

Clúster nuevo de PostgreSQL 18.4, aislado bajo
`tecnologia/backend/.local-tests/postgres-s1`, solo en 127.0.0.1:55439.
No se modificaron servicios ni bases existentes. Bases nuevas de prueba con
nombres terminados en `_test`; material de `tecnologia/rag/tests/fixtures/`
identificado como sintético. Uvicorn de comprobación usó 127.0.0.1:18080.

El objetivo del proyecto sigue siendo PostgreSQL 16/pgvector. Estas pruebas con
18.4 comprueban comportamiento real de SQL y migraciones, pero no sustituyen la
verificación final con la versión/extensión y Compose de Jonathan. Docker no
está disponible en esta máquina; no se instalaron servicios institucionales.

## Comprobaciones ejecutadas

Desde `tecnologia/backend/`:

| Comando/comprobación | Resultado |
|---|---|
| `uv sync --python <Python312/python.exe> --cache-dir .local-tests/uv-cache` | Entorno aislado instalado, lockfile generado con versiones y hashes |
| `.venv/Scripts/ruff.exe check src tests migrations` | Sin errores |
| `.venv/Scripts/ruff.exe format --check src tests migrations` | 13 archivos con formato correcto |
| `.venv/Scripts/python.exe -m pytest -q -o faulthandler_timeout=30` con DB de prueba nueva | 48 pruebas pasan; sin saltos; 1 advertencia de deprecación de Starlette/TestClient/httpx |
| OpenAPI formal y OpenAPI generado | Validados mediante openapi-spec-validator 0.7.2 dentro de la suite |
| Ejemplos y respuestas HTTP | 16 ejemplos y respuestas de los escenarios validados contra JSON Schema, incluyendo formatos |
| `python -m alembic upgrade head` | Ejecutado por la suite desde DB vacía; revisión `0001_plazas` presente |
| `python -m alembic check` | Sin diferencias entre el modelo y la migración aplicada |
| CLI CSV con `--simulacion` | 4 nuevas proyectadas, 0 existentes, 1 rechazada; sin persistencia |
| CLI CSV normal | 4 aceptadas, 0 existentes, 1 rechazada sin fuente |
| Repetición de CLI | 0 nuevas, 4 existentes, 1 rechazada; no duplica |
| Uvicorn + HTTP real | Salud 200, filtro UGEL devuelve plaza SQL correcta; RAG ausente 503, consulta vacía 422 |
| `openspec validate --all --strict --no-interactive` | 1 cambio pasa, 0 fallan, con CLI instalada 1.6.0 |

El código de salida 1 de las tres ejecuciones CLI es esperado por la fila inválida
de la muestra, no un fallo de la transacción. El README explica los códigos 0/1/2.
La suite también comprueba rollback por fallo de DB, fuente ausente, ID privado,
duplicados, límite de cierre, transición VIGENTE a VENCIDA y CERRADA explícita,
filtro vacío, dos páginas de resultados, errores del proveedor y metadatos inválidos.

Las pruebas HTTP requirieron ejecución fuera del sandbox: el event loop de Windows
quedaba bloqueado en su socket interno dentro del sandbox. Se interrumpieron esas
ejecuciones y se repitieron con permisos, sin cambiar el comportamiento del producto.
Un fallo inicial de test buscaba `publica` como subcadena de `fecha_publicacion`;
se corrigió para comprobar la ausencia de la clave JSON. La suite final pasó completa.

## Pendientes que impiden cerrar las tareas completas

| Tarea de Juan | Parte entregada/verificada | Falta para cerrar |
|---|---|---|
| 2.1 | Validación, errores, pruebas de contrato; conformidad HTTP comunicada | Revisión de interfaz interna por Henry |
| 2.2 | Manifiesto/lockfile, aplicación, migración de plazas y salud real | Esquema/migración documental acordados con Henry; reproducción PostgreSQL 16/pgvector con Jonathan |
| 2.3 | Importador/listado/filtro/detalle y escenarios con PostgreSQL real | Repetir aceptación en entorno objetivo al completar dependencia 2.2; revisión de Henry |
| 2.4 | Adaptador, 422/503, metadatos y límite, dobles solo en tests | Fábrica/recursos del proveedor acordados y búsqueda con paquete/DB/modelo reales de Henry |

Las cuatro casillas permanecen sin marcar: no sustituyen esas integraciones por
pruebas aisladas ni atribuyen revisiones no realizadas. No se tocaron el motor,
evaluador de Elio, cliente Flutter o infraestructura/CI de Jonathan. Tampoco se
fusionaron los cambios recientes de main ni se modificó el trabajo de otros.

Siguiente revisión concreta: Henry examina esquema de plazas, historia Alembic,
inyección/ciclo de vida del proveedor y traducción de errores. Jonathan incorpora
los comandos del README a Compose/CI con PostgreSQL 16. La reconciliación completa
del DEDS y la actualización de OpenSpec CLI 1.14.1 siguen siendo pendientes separados.
