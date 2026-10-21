# Contrato interno de consulta SQL para el asistente — versión 1

Cambio SDD: `herramienta-sql-asistente`. Responsable: Juan Josué.
Conformidad de Henry (consumidor) y Jonathan (operación) comunicada por Juan Josué
en el chat; trazabilidad en `docs/00-gestion/evidencia-herramienta-sql-juan.md`.
Esta interfaz es Python; no añade un endpoint ni autentica usuarios de un canal.

## Solicitud

Un diccionario con discriminador `operacion`; se rechazan campos desconocidos.
No se convierte string/float/booleano a entero ni se interpreta una pregunta libre.

| Operación | Argumentos |
|---|---|
| `catalogos` | Ninguno |
| `listar` | `ugel` opcional: string literal de 0–200 caracteres o null; `pagina`: entero estricto de 1–1000, defecto 1 |
| `detalle` | `id`: string obligatorio de 1–200 caracteres |

```json
{"operacion":"catalogos"}
```

```json
{"operacion":"listar","ugel":"UGEL-DEMO-A","pagina":1}
```

```json
{"operacion":"detalle","id":"demo-001"}
```

Una UGEL ausente/null significa sin filtro; `""` conserva el filtro vacío literal.
La herramienta rechaza SQL, tabla, orden, fecha, estado, timeout, habilitación,
credenciales y resultados como campos de entrada. No recibe el texto libre del
usuario: Henry debe convertirlo a esta estructura fuera de la herramienta.

## Resultado

Modelo Pydantic; usar `model_dump(mode="json")` para serializar fechas y UUID.
El ID lo genera la herramienta por llamada. `origen:SQL` identifica el origen de
los datos en éxito; en un error no implica que exista evidencia recuperada.

```json
{
  "version":"1",
  "origen":"SQL",
  "id_solicitud":"6c1d6eb5-054f-4d72-8515-e738b4b89700",
  "ok":true,
  "operacion":"listar",
  "datos":{"total":0,"pagina":1,"tamano":20,"plazas":[]}
}
```

`datos` es `Catalogos`, `ListadoPlazas` o `Plaza`, según la operación: los mismos
schemas públicos del backend S1. No se añaden datos del modelo ni el campo `publica`.
Orden: publicación descendente e ID; cierre igual a hoy sigue vigente en Lima.
El detalle de una plaza pública vencida/cerrada conserva su estado actual y fuente.

```json
{
  "version":"1",
  "origen":"SQL",
  "id_solicitud":"6c1d6eb5-054f-4d72-8515-e738b4b89700",
  "ok":false,
  "error":{"codigo":"SERVICIO_NO_DISPONIBLE","mensaje":"Consulta temporalmente no disponible."}
}
```

En error no hay `datos` ni argumentos devueltos. En éxito no hay `error`.

| Código | Significado |
|---|---|
| `ENTRADA_INVALIDA` | Estructura, operación, campos, tipos o límites inválidos |
| `HERRAMIENTA_DESHABILITADA` | Solicitud válida y control del operador apagado |
| `NO_ENCONTRADO` | ID privado o inexistente, con el mismo mensaje |
| `TIEMPO_AGOTADO` | PostgreSQL cancela una sentencia por tiempo excedido |
| `SERVICIO_NO_DISPONIBLE` | Error esperado de DB/conexión |
| `ERROR_INTERNO` | Fallo inesperado sin detalles internos |

## Configuración del operador

`AsistenteSqlSettings` es independiente de `Settings` HTTP. Solo se lee al
construir la herramienta. Variables exactas:

- `ASISTENTE_SQL_HABILITADO`: `true` o `false`; ausente = `false`.
- `ASISTENTE_SQL_STATEMENT_TIMEOUT_MS`: entero decimal de 100–10000; ausente = 3000.

Los valores inválidos fallan explícitamente, sin imprimir el valor recibido.
Los argumentos de una consulta no pueden modificar estos controles. Cambiar
variables requiere volver a construir la instancia, sin alterar instancias activas.
No se cambia la URL de DB ni el contrato de `/api/v1/salud`.

## Composición y operación

La herramienta recibe un Engine PostgreSQL gestionado por el llamador confiable.
Se valida la entrada antes de comprobar habilitación; una solicitud rechazada o
deshabilitada no abre conexiones. Cada ejecución habilitada tiene Session y
transacción de solo lectura propias, en un hilo fuera del event loop. El Engine
se comparte como pool, no se dispone por consulta; su dueño lo cierra al terminar
la aplicación. Una cancelación del consumidor no detiene por sí sola el hilo SQL;
la DB conserva su límite por sentencia y el bloque termina liberando la conexión.

El timeout es por sentencia, no por solicitud total: el listado ejecuta conteo y
selección. Conexión/adquisición tienen los límites del Engine. No hay reintentos
automáticos ni resultados parciales. Tras un error se revierte la transacción y
las opciones locales no afectan otras consultas del pool.

El control de habilitación es operativo dentro del proceso confiable; no es una
autenticación de usuarios. La futura conexión a LangGraph o a un canal público
deberá revisar acceso, interpretación y traducción de estos errores por separado.

Ejemplo de composición desde la raíz del workspace, con variables del operador
ya configuradas (sin `true`, la respuesta será HERRAMIENTA_DESHABILITADA):

```python
import asyncio
from sqlalchemy import create_engine
from willakuy_backend.asistente_sql import HerramientaSqlAsistente
from willakuy_backend.config import AsistenteSqlSettings, Settings

engine = create_engine(
    Settings.from_env().database_url,
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args={"connect_timeout": 3},
)
try:
    herramienta = HerramientaSqlAsistente(engine, AsistenteSqlSettings.from_env())
    resultado = asyncio.run(herramienta.ejecutar({"operacion": "listar", "pagina": 1}))
    print(resultado.model_dump_json())
finally:
    engine.dispose()
```

En un consumidor que ya tenga event loop, usar `await herramienta.ejecutar(...)`,
sin `asyncio.run`. No registrar solicitudes/resultados en producción; la impresión
anterior sirve para comprobación local con datos sintéticos. Mantener el Engine sin
echo SQL y no habilitar logging de parámetros en la composición del consumidor.

## Pruebas reproducibles

Solo pruebas sin PostgreSQL (comprobación parcial de contrato/errores, no aceptación):

```bash
uv run --no-sync pytest tecnologia/backend/tests -m 'not postgres' -q
```

Aceptación de esta interfaz y regresión backend, usando un servidor PostgreSQL 16
con pgvector y usuario local de pruebas capaz de crear DB temporales:

```bash
# Configurar WILLAKUY_TEST_ADMIN_URL en el entorno, sin publicarla ni imprimirla.
uv run --no-sync pytest tecnologia/backend/tests/test_asistente_sql_postgres.py -q
```

Este archivo crea su propia DB temporal con el helper de S1, aplica Alembic desde
cero y la elimina al terminar. No usa ni modifica las DB del backend/evaluador que
ejecuta otra suite. El runner general y la CI la descubren sin cambios adicionales.
Las pruebas comprueban solo lectura/timeout reales, errores, concurrencia, privacidad,
vigencia y equivalencia con HTTP; no invocan LLM ni embeddings en la herramienta.

Semántica de operación: [transacciones PostgreSQL 16](https://www.postgresql.org/docs/16/sql-set-transaction.html)
y [configuración local por transacción](https://www.postgresql.org/docs/16/functions-admin.html#FUNCTIONS-ADMIN-SET).
