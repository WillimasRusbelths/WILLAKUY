# Ejecución del Sprint 4

## I1 — Aceptación reproducible del asistente de plazas

Estado: el runner se ejecutó contra la API real de J2 y PostgreSQL 16 (ver la sección "Ejecución real" al final). Las pruebas de `pytest` usan una API doble y no sustituyen esa ejecución.

### Qué hace

`tecnologia/infra/acceptance_asistente_plazas.py` crea una base PostgreSQL 16 temporal, aplica las
migraciones, carga el CSV sintético de plazas de Sprint 2 (`plazas-sinteticas.csv`), arranca la API
real y comprueba por HTTP el contrato de J1. El asistente se habilita solo dentro del runner
(`ASISTENTE_SQL_HABILITADO=true`); por defecto sigue en `false`.

| Escenario | Esperado |
|---|---|
| `herramienta_deshabilitada_503` | Sin habilitar, 503 `HERRAMIENTA_DESHABILITADA` |
| `rutas_existentes_conservadas` | Salud y listado REST siguen en 200 |
| `catalogos_200`, `listar_vigentes`, `detalle_publico` | 200 `resultado`, origen `SQL` |
| `consulta_recortada` | La consulta devuelta no trae espacios exteriores |
| `listar_por_ugel_coherente_con_rest` | Las plazas del asistente están en el listado REST |
| `listar_vacio_conserva_total_0` | UGEL inexistente: `total: 0` y `plazas: []` |
| `privada_indistinguible_de_inexistente` | 404 `NO_ENCONTRADO` con el mismo mensaje |
| `no_soportada_sin_datos` | 200 `no_soportada`, sin `datos` |
| `entrada_invalida_422` | 422 `ENTRADA_INVALIDA` antes de acceder a SQL |
| `db_caida_503_y_recuperacion` | 503 `SERVICIO_NO_DISPONIBLE` y luego 200 |
| `db_temporal_eliminada` | La base temporal ya no existe al terminar |

### Requisitos

- PostgreSQL 16 **con la extensión pgvector** (las migraciones ejecutan `CREATE EXTENSION vector`; la imagen `postgres:16` simple no la trae, sí `pgvector/pgvector:pg16`) y `WILLAKUY_TEST_ADMIN_URL` con `postgresql+psycopg://` (el valor no se imprime).
- Dependencias del grupo `acceptance`. Si falta algo, el runner marca el escenario como
  **bloqueado** y no ejecuta nada.

### Cómo ejecutarlo

    uv sync --locked --all-packages --group acceptance
    $env:WILLAKUY_TEST_ADMIN_URL = "postgresql+psycopg://usuario:clave@127.0.0.1:5432/postgres"
    uv run --no-sync python -m tecnologia.infra.acceptance_asistente_plazas

### Salida y apagado

- Evidencia en `.artifacts/s4/aceptacion/` (ignorada por git): `resultado.json`, `api-deshabilitada.log`
  y `api-habilitada.log`. Registra commit, árbol sucio, versiones y el nombre de la base temporal.
- Sale con código 1 si algo falla o está bloqueado, y declara `cierra_s4: false`.
- Al terminar detiene la API y elimina la base temporal; comprueba que ya no existe.

### Límites

- Las pruebas de `pytest` usan una API doble y no equivalen a aceptación real.
- No cubre Flutter ni el recorrido con fallo recuperable (I2), ni el 504 del límite de consulta SQL.
- Los valores esperados (`demo-001` pública, `demo-privada` no) dependen del CSV sintético vigente.

## Ejecución real

- Fecha: 2026-11-13.
- Código ejecutado: `origin/main` (4a88ef3) combinado en una rama local temporal con `origin/codex/s4-j2-api-asistente-plazas` (917e142). Esa combinación no se subió ni se tocaron las ramas de J2.
- Entorno: PostgreSQL 16.16 (Debian 16.16-1.pgdg12+1) en Docker (`pgvector/pgvector:pg16`, puerto 55432), base temporal `willakuy_9861e5acf5504191_test`.
- Resultado: `apto: true`, código de salida 0. Aprobados: carga del CSV sintético (4 filas aceptadas), los 12 escenarios de la tabla y la eliminación de la base temporal.
- Evidencia local: `.artifacts/s4/aceptacion/resultado.json` y los logs de la API (no se versionan).

Observaciones:

- Con `postgres:16` simple la migración falla por la falta de `vector`; por eso el requisito de pgvector.
- Esta ejecución no cierra S4: faltan I2 (Flutter) y que J2 esté integrada en `main`.
