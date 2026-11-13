# Ejecución del Sprint 4

## I1 — Aceptación reproducible del asistente de plazas

Estado: el runner y sus pruebas con dobles están listos. **Todavía no se ejecutó contra la API real**:
la ruta `POST /api/v1/asistente/plazas` (J2) no está en `main`. Esta página registra solo lo
ejecutado; el resultado real se agregará cuando J2 esté integrada.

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

- PostgreSQL 16 local y `WILLAKUY_TEST_ADMIN_URL` con `postgresql+psycopg://` (el valor no se imprime).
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