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

## I2 — Recorrido Flutter, API y SQL reales

Ejecutado el 2026-11-13 con `apto: true` y código de salida 0. No cierra S4: falta EL1 (casos de Elio) y la revisión de otra persona.

### Cómo ejecutarlo

Requiere el checkout con J2 (API del asistente) y W2 (pestaña Asistente), PostgreSQL 16 con pgvector, `WILLAKUY_TEST_ADMIN_URL` y el Chromium de Playwright (`playwright install chromium`).

    cd tecnologia/app
    flutter pub get --enforce-lockfile
    flutter build web --no-pub --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:8000
    cd ../..
    uv run --no-sync python -m tecnologia.infra.acceptance_asistente_flutter

Sin J2, sin el build de Flutter o sin que el build incluya el asistente, el runner marca el requisito como **bloqueado** y no ejecuta el recorrido.

### Qué recorre

| Paso | Esperado |
|---|---|
| `abrir_asistente` | La pestaña Asistente abre con su título |
| `asistente_resultado_con_fuente` | Plazas vigentes: POST 200, "Fuente: SQL", plaza DEMO-001 y enlace "Abrir fuente" |
| `asistente_vacio` | UGEL inexistente: mensaje de vacío |
| `asistente_fuera_de_alcance` | Consulta no soportada: mensaje de alcance |
| `asistente_fallo_y_reintento_sin_duplicados` | Con la base caída: POST 503, botón Reintentar y borrador conservado; al restaurar, un solo POST nuevo con 200 |
| `regresion_plazas_y_documentos` | Listado y detalle de Plazas con 200 y la pestaña Documentos carga |
| `db_temporal_eliminada` | La base temporal ya no existe |

### Resultado real

- Código: `origin/main` (4a88ef3) + J2 (917e142) + W (e12151e) + runner I2 (e8dd5b8), en una rama local temporal que no se subió.
- Versiones: Flutter 3.35.7 â€¢ channel [user-branch] â€¢ unknown source; Chromium 151.0.7922.34; Playwright 1.62.0; Python 3.12.6; PostgreSQL 16.16 (Debian 16.16-1.pgdg12+1).
- Solicitudes POST al asistente: 5, con estados 200, 200, 200, 503, 200 (el 503 es la base caída provocada; el último 200 es el reintento).
- Evidencia local, no versionada: `.artifacts/s4/recorrido/` con `resultado.json`, logs de API y web, y una captura por paso.

### Límites

- No sustituye a EL1: los casos de Elio todavía no están integrados.
- No ejerce el flujo documental con E5: solo comprueba que la pestaña Documentos carga. "Abrir fuente" se comprueba visible, sin abrirla.
- No cubre el 504 del límite de consulta SQL ni dispositivos móviles; usa Chromium de escritorio.
- Los textos esperados dependen de la vista de W2 y del CSV sintético vigente.
