# Ejecución — Sprint 6

## I1 — Respaldo y restauración aislados

**Responsable:** Jhonatan Conde Taquiri
**Fecha de ejecución:** 2026-11-19 (America/Lima)
**Rama:** `feat/s6-jhonathan-respaldo-restauracion`
**Commit probado:** `a958d098a1dc75c92d0f0e8e098d60f90fa49b22`
**Criterio de cierre:** `cierra_s6_i1: true` en `.artifacts/s6/respaldo/resultado.json`

### Qué se entrega

- `tecnologia/infra/respaldo.py`: respaldo con `pg_dump -Fc` y restauración con
  `pg_restore --single-transaction --exit-on-error --no-owner`, ejecutados con `docker exec`
  en el contenedor de pruebas (`willakuy-pg16`, configurable con `WILLAKUY_PG_CONTAINER`).
  No se pasan contraseñas a los procesos.
- `tecnologia/infra/tests/test_respaldo.py`: 11 pruebas unitarias que no necesitan Docker.
- `tecnologia/infra/acceptance_respaldo.py`: runner contra PostgreSQL 16 real con bases temporales.

### Interfaz para J2, H2 y W2

```powershell
python -m tecnologia.infra.respaldo respaldar --origen <URL> --archivo <ruta.dump>
python -m tecnologia.infra.respaldo restaurar --archivo <ruta.dump> --destino <URL> --origen <URL> [--sha256 <hash>]
```

Desde Python: `respaldar`, `restaurar`, `inventario_tablas`, `destino_vacio` y `metadatos`
en `tecnologia.infra.respaldo`. Reglas:

- El destino debe **existir y estar vacío** (sin tablas, vistas, secuencias ni extensiones
  distintas de `plpgsql`); por ejemplo, una base de `temporary_databases`.
- El destino debe ser distinto del origen. Si se indica `--sha256`, debe coincidir.
- Cada rechazo devuelve `{"ok": false, "error": ...}` y no altera origen ni destino.
- Las URL usan `postgresql+psycopg://`; los respaldos de prueba quedan en `.artifacts/`.

### Escenarios de aceptación

| # | Escenario | Qué comprueba |
|---|---|---|
| 1 | `respaldo_con_hash` | Genera el respaldo, calcula su SHA-256 y registra versiones |
| 2 | `restauracion_en_destino_nuevo` | Tablas y filas del destino iguales al origen; mismo pgvector y Alembic |
| 3 | `rechaza_archivo_invalido` | Rechaza un archivo ajeno y uno truncado; el destino sigue vacío |
| 4 | `rechaza_destino_ocupado` | Rechaza un destino con datos y los conserva |
| 5 | `rechaza_destino_igual_al_origen` | Rechaza restaurar sobre el origen y lo conserva |
| 6 | `reversion_transaccional` | Un error a mitad de la restauración deja el destino como estaba |

### Resultado real

- Comando: `python -m tecnologia.infra.acceptance_respaldo`
- Resultado: `cierra_s6_i1: true`, 6 de 6 escenarios aprobados.
- SHA-256 del respaldo: `6103e08046c10418c44133d7dfbd8e8b1c2af9875e6117f66f7fcaeb7a5396bf` (10146 bytes).
- PostgreSQL `16.16 (Debian 16.16-1.pgdg12+1)`, pgvector `0.8.7`, revisión de Alembic `0002_corpus_rag`.
- Tiempos observados en este equipo: respaldo 0.19 s; restauración 0.31 s.
- Restauración: 6 tablas, con las mismas filas que el origen.

Detalle completo: [resultado-i1.json](evidencia-s6-jhonatan/resultado-i1.json).

### Límites

- Ensayo local con datos sintéticos y bases temporales; no usa datos ni acceso de la DREA.
- El archivo truncado lo detecta `pg_restore --list` antes de restaurar; la reversión
  transaccional se comprueba con un conflicto provocado a mitad de la restauración
  (escenario 6).
- Los tiempos son de un solo equipo y no son una medición de despliegue.
- I2 usa el procedimiento de I1 con las plazas y el corpus de EL1.

## I2 · Aceptación integrada

Compile Flutter con `API_BASE_URL=http://127.0.0.1:8000`, instale Chromium de
Playwright y configure `RAG_MODEL_MANIFEST` y `WILLAKUY_TEST_ADMIN_URL` con el
entorno de pruebas. `WILLAKUY_PG_CONTAINER` identifica el contenedor de ese
mismo PostgreSQL 16 de pruebas.

```sh
uv run --no-sync python -m tecnologia.infra.acceptance_restauracion
```

El recorrido genera `.artifacts/s6/integracion/resultado.json`, las capturas
de las dos fuentes y los registros de los servidores. Para repetirlo, indique
un directorio de evidencia nuevo con `--output`. Trabaja con bases temporales
y datos sintéticos. El respaldo de prueba se elimina al finalizar.

[Reporte aprobado](evidencia-s6-cierre/aceptacion-i2.json) · [GitHub Actions](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44576092972) ·
[Capturas](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44576092972/artifacts/14556079526)
