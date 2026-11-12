# Entrega de Henry — Sprint 4, H1 y H2

Fecha: 2026-11-12, America/Lima. Implementación preparada sobre `main`
`4a88ef33ba8458d7d987a4247910b017ed55dc40`. Responsable de tareas: Henry;
implementación y comprobación de esta entrega: Codex por solicitud de Henry.

H1 y H2 tienen implementación y pruebas aisladas. La integración contra J1/J2,
la aceptación con PostgreSQL real y Flutter, la revisión conjunta y el merge
siguen pendientes. Esta entrega no cierra S4 ni la aceptación de S3.
Elio coordina el [checklist compartido](../../openspec/changes/sprint-04-asistente-plazas-sql/tasks.md)
a partir de la evidencia del PR; este archivo no atribuye revisiones humanas,
horas trabajadas ni conformidad de consumidores.

## H1: gramática v1

[Intérprete](../../tecnologia/backend/src/willakuy_backend/asistente_plazas/interpretacion.py)
puro, sin DB, LLM ni configuración. `interpretar(consulta)` devuelve una
`SolicitudCatalogos`, `SolicitudListado`, `SolicitudDetalle` o `None`.
Texto inválido produce `ValueError` con mensaje fijo, antes de cualquier SQL.

| Forma admitida | Operación SQL |
|---|---|
| `¿Qué UGEL están disponibles?` | `catalogos` |
| `¿Qué plazas vigentes hay?` o `plazas vigentes` | `listar`, sin filtro, página 1 |
| Cualquiera de las dos formas de listado seguida de `en <literal>` | `listar`, UGEL literal, página 1 |
| `detalle <literal>` | `detalle`, ID literal |

Se recorta el exterior y se exige texto de 1–500 caracteres después del recorte.
Las palabras de control aceptan mayúsculas/minúsculas, `qué/que`, `están/estan`
y separadores de espacio. Se admite signo final `?`; un signo inicial `¿`
requiere cierre. No se modifican mayúsculas, tildes ni espacios de los filtros.

Un literal sin comillas tiene 1–200 caracteres de palabra Unicode o de
`./:@%+-`. Un valor con espacios u otros signos debe encerrarse en comillas
simples o dobles; se conserva exactamente su interior. No se interpretan escapes
ni se aceptan literales vacíos, solo blancos o con saltos de línea. Los valores
que contienen `?` se escriben entre comillas para distinguirlos de la puntuación.
Ejemplos sintéticos: `plazas vigentes en UGEL-DEMO-A`,
`plazas vigentes en "UGEL  Démo A"`, `detalle demo-001`.

Se exige coincidencia completa. Preguntas documentales, mixtas, múltiples filtros,
paginación libre, comandos SQL y demás texto ajeno a estas formas devuelven
`None`. Un nombre UGEL desconocido se envía literalmente a SQL; un resultado
vacío no provoca quitar el filtro ni repetir la consulta. Un texto encerrado
como literal sigue siendo un filtro, nunca una sentencia SQL.

Estas reglas hacen explícita la gramática inicial de H1. Juanjo, Williams y Elio
deben contrastarla al integrar contrato, ejemplos de pantalla y casos compartidos.
No se atribuye un acuerdo nuevo del equipo por documentarlas aquí.

## H2: servicio y punto de integración

[Servicio](../../tecnologia/backend/src/willakuy_backend/asistente_plazas/servicio.py):
`ServicioAsistentePlazas(herramienta).consultar(consulta)` es asíncrono. Recibe la
[herramienta SQL v1](../api/asistente-sql-interface.md) construida por el dueño
del Engine; no crea ni dispone pools, no cambia habilitación/timeout y no reintenta.

```python
from willakuy_backend.asistente_plazas.servicio import ServicioAsistentePlazas
from willakuy_backend.asistente_sql import HerramientaSqlAsistente
from willakuy_backend.config import AsistenteSqlSettings

# engine lo administra el ensamblaje del backend; no se crea por consulta.
servicio = ServicioAsistentePlazas(
    HerramientaSqlAsistente(engine, AsistenteSqlSettings.from_env())
)
respuesta = await servicio.consultar("plazas vigentes")
```

| Salida interna | Tratamiento por J2 |
|---|---|
| `ConsultaNoSoportada` | 200 con `consulta` y `estado:no_soportada`, cero llamadas a la herramienta |
| `ResultadoCatalogos`, `ResultadoListado`, `ResultadoDetalle` | 200 con `consulta`, `estado:resultado`, `operacion`, `origen:SQL`, `datos` |
| `ErrorConsulta` | Traducir al sobre HTTP de J1; conserva el objeto SQL, código, mensaje e ID |
| `ValueError` de consulta | 422 sin invocar herramienta |
| Excepción inesperada | El adaptador devuelve el 500 genérico; no publicar la excepción |

Los modelos de resultado admiten `model_dump(mode="json")`. Los datos SQL
mantienen identidad del modelo, orden, fuentes y estados; no se recalcula
vigencia. La cancelación se propaga y no inicia un segundo intento. La
herramienta conserva su control deshabilitado por defecto y sus límites SQL.
J2 debe validar exclusivamente `{"consulta":"..."}`, rechazar campos extra
y mapear los errores según el [diseño S4](../../openspec/changes/sprint-04-asistente-plazas-sql/design.md).
Este servicio no añade la ruta ni modifica OpenAPI.

## Evidencia y reproducción

Comprobaciones locales sobre un snapshot de las fuentes del backend, entradas
de prueba y contratos obtenidos del commit base mediante el conector GitHub.
No es una ejecución integral del repositorio ni una aceptación con DB real.
Python 3.12.14; pytest 9.1.1 y Ruff 0.17.1. Las dependencias de comprobación
con entrada en `uv.lock` se fijaron a sus versiones del lock; backend/RAG se
instalaron como paquetes editables. No se cambian manifiestos ni lockfiles.

| Comprobación | Resultado local |
|---|---|
| Nuevas pruebas H1/H2 | 84 aprobadas |
| Backend con `-m 'not postgres'`, incluidas H1/H2 | 243 aprobadas; 28 PostgreSQL excluidas expresamente |
| Ruff y formato de los cinco archivos Python nuevos | Aprobados |
| OpenSpec 1.14.1, `validate --all --strict --no-interactive` | 7/7 aprobados, telemetría y comprobación de actualización desactivadas |
| `git diff --check` | Aprobado |

Las pruebas cubren catálogo/listado/detalle, límites de texto y filtros,
preservación literal, preguntas mixtas, conservación de datos/fuentes, cero/una
invocación, los seis errores SQL, vacío sin ampliar filtros, reintento explícito
y cancelación. Incluyen la herramienta real apagada y una conexión local
inaccesible; esos negativos no acreditan lectura de PostgreSQL real. Los dobles
de herramienta viven exclusivamente en tests. Se observa una advertencia
preexistente de Starlette sobre TestClient/httpx, sin modificar dependencias.

En el workspace instalado del proyecto, desde su raíz:

```bash
uv run --no-sync pytest tecnologia/backend/tests/test_asistente_plazas_interpretacion.py tecnologia/backend/tests/test_asistente_plazas_servicio.py -q
uv run --no-sync pytest tecnologia/backend/tests -m 'not postgres' -q
uv run --no-sync ruff check tecnologia/backend/src/willakuy_backend/asistente_plazas tecnologia/backend/tests/test_asistente_plazas_interpretacion.py tecnologia/backend/tests/test_asistente_plazas_servicio.py
uv run --no-sync ruff format --check tecnologia/backend/src/willakuy_backend/asistente_plazas tecnologia/backend/tests/test_asistente_plazas_interpretacion.py tecnologia/backend/tests/test_asistente_plazas_servicio.py
```

OpenSpec: ejecutar la validación anterior con `OPENSPEC_TELEMETRY=0` y
`OPENSPEC_NO_UPDATE_CHECK=1` configurados en el entorno. La integración HTTP,
el recorrido con PostgreSQL/Flutter y sus versiones/resultados se registrarán
cuando se ejecuten; no están acreditados por estas pruebas aisladas.
