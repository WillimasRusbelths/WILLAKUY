# Ejecución del Sprint 2 — Evidencia (E4 · Jhonatan)

Registro histórico aportado en I1/I2. Fecha: 2026-10-24 (America/Lima).
Equipo: Windows + Docker Desktop 28.0.4, Compose v2.34.0. Las contraseñas se
cargan desde `tecnologia/infra/.env` (ignorado por Git) y no se reproducen aquí.

## I1 · Diagnóstico y recuperación de PostgreSQL local

### Diagnóstico (antes de corregir)
| Punto | Hallazgo |
|---|---|
| Motor | Docker Desktop 28.0.4; estaba detenido, se inició el servicio. |
| Contexto | `desktop-linux` (Docker Desktop en Windows). |
| Contenedor | No existía ningún contenedor del proyecto `willakuy`. |
| Puerto | Esperado `127.0.0.1:55432 -> 5432` (definido en `compose.yaml`). |
| Causa | La base nunca se había creado en este equipo; no hay volumen dañado. |

Diferencia problema DB vs. preparación de E5: la causa fue ausencia del
contenedor de base de datos, no el modelo de embeddings. La preparación de E5
(descarga/verificación del modelo) es independiente y no interviene en I1.

### Recuperación (comandos)
    docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml up -d --wait db
    docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml ps
    docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml exec db psql -U willakuy -d willakuy -P pager=off -c "SELECT version();" -c "CREATE EXTENSION IF NOT EXISTS vector;" -c "SELECT extname, extversion FROM pg_extension WHERE extname='vector';"

### Resultados
- Contenedor `willakuy-db-1`: `Up (healthy)`, imagen `pgvector/pgvector:0.8.1-pg16`, puerto `127.0.0.1:55432->5432`.
- Volumen `willakuy_postgres_data` creado; datos conservados.
- `SELECT version()` -> PostgreSQL 16.12 (Debian) x86_64.
- Extensión `vector` version `0.8.1`.

### DB temporal: prueba SQL inicial y cierre
    exec db psql -U willakuy -d postgres    -c "CREATE DATABASE willakuy_tmp;"
    exec db psql -U willakuy -d willakuy_tmp -c "CREATE EXTENSION vector;" -c "CREATE TABLE t (id int, e vector(3));" -c "INSERT INTO t VALUES (1,'[1,2,3]');" -c "SELECT id, e FROM t;"
    exec db psql -U willakuy -d postgres    -c "DROP DATABASE willakuy_tmp;"

Resultado: CREATE DATABASE / CREATE EXTENSION / CREATE TABLE / INSERT 0 1 /
fila `1 | [1,2,3]` / DROP DATABASE. La base temporal acepta DDL y el tipo vector y se cierra sin afectar la base
del proyecto. Este registro no muestra `alembic upgrade head`; la aplicación
de las migraciones reales debe comprobarse en la aceptación integrada.

### Estado
I1: diagnóstico y recuperación local reportados por Jhonathan. PostgreSQL 16 y
pgvector responden; DB temporal creada/cerrada sin borrar volúmenes. La evidencia
de migraciones Alembic y de integración se completa en la ejecución final de abajo.

## I2 · Secuencia operativa de arranque y regresión

Principio: sin cambiar versiones. Imágenes fijadas por digest en `compose.yaml`.
El modelo E5 se descarga y verifica ANTES de arrancar la API; no se precalienta
el proceso de la API. SQL y disponibilidad documental se comprueban por separado.

### Orden de arranque
1. Verificar/descargar el modelo E5 (paso explícito, previo al arranque):
       uv run --no-sync willakuy-rag descargar-modelo --destino "$HOME/.cache/willakuy/e5"
   Editar `tecnologia/infra/.env` para que `RAG_MODEL_DIR` apunte a ese directorio.
2. Levantar la base y aplicar migraciones (paso previo a la API):
       docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml up -d --wait db
       docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml run --rm migrate
3. Levantar la API (ya con el modelo verificado):
       docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml up -d --wait api

### Comprobaciones separadas
- Disponibilidad SQL (consulta de plazas, independiente del modelo):
       GET /api/v1/plazas
- Disponibilidad documental (recuperación RAG, usa el modelo E5):
       GET /api/v1/documentos/disponibilidad
  Solo 200 con `{"estado":"disponible"}` permite comenzar la búsqueda; 503 significa
  preparación/fallo del modelo o almacenamiento no disponible. Buscar usa otra ruta:
  `GET /api/v1/documentos/buscar?q=...`.

### Regresión / CI
CI mantiene todas las suites (OpenSpec, Python con DB/modelo, Flutter, navegador,
imagen API y Compose). No se cambian versiones ni se reduce ninguna suite.

### Evidencia reproducida en este equipo
- `docker compose config --quiet` -> código de salida 0 (Compose válido).
- En este registro inicial el arranque y CI estaban pendientes. H1/H2 y J1/J2
  ya están integrados en main. La ejecución final se documenta por separado.

## Integración final I2–I4, por delegación de Williams a Codex

El usuario autorizó completar las entregas restantes, corregir e integrar S2.
Ejecutor y revisor técnico de esta fase: Codex. No se atribuye una reunión,
revisión humana de los cinco ni dedicación trabajada que no estén registradas.

Se conserva el diagnóstico local de I1 anterior. La aceptación final usa las
bases aleatorias propias del runner y aplica `alembic upgrade head` desde cero;
registra versión PostgreSQL, extensión vector y revisión Alembic. No recupera
ni modifica servicios en las computadoras de los integrantes.

| Escenario | Comprobación exigida en modo real |
|---|---|
| Proceso frío | SQL operativo durante preparación; primera búsqueda desde Flutter tras disponibilidad, sin búsqueda de calentamiento |
| Doble envío | Dos clics consecutivos y Enter durante espera generan una sola solicitud real; pausa controlada de 750 ms solo en este escenario |
| Caída de DB propia | Salud, plazas, disponibilidad y búsqueda devuelven 503; recuperan sin reiniciar API ni volver a cargar E5 |
| Modelo ausente/alterado | Dos procesos con manifiestos inválidos: documental 503, SQL y validación 422 conservados |
| Recuperación y reinicio | Restaurar manifiesto válido; PID distinto, una sola carga E5 y primera búsqueda desde Reintentar con consulta conservada |
| Regresión | Evaluador real cargado/vacío, CSV/PDF inválido, HTTP/SQL, Flutter y build sin omitir suites |

La instrumentación vive exclusivamente en `tecnologia/infra/tests/`, envuelve
el encoder y retriever reales y no se importa desde la API de producción. Cuenta
cargas por PID y separa tiempo de preparación, espera operativa y latencia de
búsqueda. La copia alterada conserva pesos y cambia un checksum en su manifiesto;
no altera los artefactos válidos. Los pesos temporales no se publican como evidencia.

Comandos: los de [la guía vigente](arranque-s1.md). El límite operativo es 120 s,
configurable; Flutter conserva 15 s. Resultados aprobados: [CI 40793128304](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40793128304),
285 pruebas Python + 55 subcasos, 32 Flutter y aceptación completa en modo real.
Las 18 comprobaciones, PID, tiempos separados, hashes y migración Alembic están en
[el acta de cierre](cierre-s2.md) y [resultado JSON](evidencia-s2-cierre/resultado.json).
La recuperación local de I1 se conserva como evidencia histórica; la aceptación
final demuestra la operación integrada en CI, no cambios en otra computadora.
