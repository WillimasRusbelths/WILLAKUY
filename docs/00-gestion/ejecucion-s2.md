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
       GET /api/v1/documentos?consulta=...
  Se comprueban por separado: una falla del modelo no debe afectar la ruta SQL.

### Regresión / CI
CI mantiene todas las suites (OpenSpec, Python con DB/modelo, Flutter, navegador,
imagen API y Compose). No se cambian versiones ni se reduce ninguna suite.

### Evidencia reproducida en este equipo
- `docker compose config --quiet` -> código de salida 0 (Compose válido).
- Arranque completo (modelo + API) y CI publicada: pendientes de módulo real
  H1/H2 y contrato de URL (J1); se registran al ejecutarse, sin presentar la
  validación de YAML como CI aprobada.
