# Ejecución del Sprint 2 — Evidencia (E4 · Jhonatan)

Entorno local de aceptación integrado. Fecha: 2026-10-24 (America/Lima).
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

### DB temporal: migrar y cerrar
    exec db psql -U willakuy -d postgres    -c "CREATE DATABASE willakuy_tmp;"
    exec db psql -U willakuy -d willakuy_tmp -c "CREATE EXTENSION vector;" -c "CREATE TABLE t (id int, e vector(3));" -c "INSERT INTO t VALUES (1,'[1,2,3]');" -c "SELECT id, e FROM t;"
    exec db psql -U willakuy -d postgres    -c "DROP DATABASE willakuy_tmp;"

Resultado: CREATE DATABASE / CREATE EXTENSION / CREATE TABLE / INSERT 0 1 /
fila `1 | [1,2,3]` / DROP DATABASE. La base temporal acepta migración con tipo
vector y se cierra sin afectar la base del proyecto.

### Estado
I1: **completada**. PostgreSQL 16 y pgvector responden; base temporal migra y
cierra; no se borraron volúmenes ni datos ajenos.
