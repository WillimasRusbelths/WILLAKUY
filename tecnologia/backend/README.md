# Backend S1 de WILLAKUY

Implementación de Juan Josué: FastAPI, plazas en PostgreSQL, importador CSV,
flujo Alembic y adaptador de recuperación. Contrato público:
[`../../docs/api/openapi.yaml`](../../docs/api/openapi.yaml).
No incluye el motor RAG de Henry ni Compose/CI de Jonathan.

## Instalación

Desde `tecnologia/backend/`, con Python 3.12 y uv 0.11.7:

```powershell
uv sync --locked --python 3.12
```

`uv.lock` fija dependencias y hashes. No modificar TLS ni usar índices inseguros.
En este equipo Python 3.12.0 está disponible como `python`; si el lanzador de
Windows no detecta esa instalación, pasar su ruta completa a `--python`.
No se requiere instalar globalmente las bibliotecas del backend.

## Configuración y migraciones

La API lee variables del proceso; no carga `.env` automáticamente. Ver
`.env.example` para nombres y valores sintéticos de desarrollo. Por ejemplo,
con la base local preparada por Jonathan:

```powershell
$env:DATABASE_URL='postgresql+psycopg://willakuy:local-example@127.0.0.1:5432/willakuy'
uv run --locked alembic upgrade head
uv run --locked alembic current
uv run --locked uvicorn willakuy_backend.api:create_app --factory --host 127.0.0.1 --port 8000
```

Los valores de ejemplo no son credenciales institucionales ni crean una DB.
Mantener credenciales reales fuera de Git. La configuración ausente/inválida
falla sin imprimir la URL. El arranque no crea tablas: usar Alembic con el usuario
de migraciones; configurar después el usuario de ejecución con permisos de datos.
`/api/v1/salud` consulta `SELECT 1`: informa salud de DB, no disponibilidad del modelo.

El objetivo de despliegue es PostgreSQL 16 con pgvector. La verificación local
inicial usó PostgreSQL 18.4 aislado; sigue pendiente repetirla con el entorno
de Jonathan. La migración `0001_plazas` crea solo plazas. Henry debe acordar el
esquema RAG y entregar sus migraciones, enlazadas a esta historia Alembic única.

## Importación y consulta

En otra terminal, cargar `DATABASE_URL` también. Para desarrollo/pruebas únicamente:

```powershell
uv run --locked willakuy-importar ../rag/tests/fixtures/plazas-sinteticas.csv --simulacion
uv run --locked willakuy-importar ../rag/tests/fixtures/plazas-sinteticas.csv
```

La muestra está identificada como sintética; no representa plazas institucionales
ni se ingiere automáticamente al iniciar el producto. El operador elige archivos
autorizados en producción. No existe un endpoint de importación.

Columnas exactas: `id,codigo,institucion,ugel,cargo,fecha_publicacion,fecha_cierre,estado,fuente_url,publica`.
`publica` admite `true/false`; fechas `AAAA-MM-DD`; cierre >= publicación;
fuente HTTP(S) válida sin credenciales; campos de identidad/UGEL/cargo no vacíos.
La validación sintáctica de URL no acredita que una fuente sea oficial/autorizada:
esa selección corresponde al operador y al equipo.

La identidad es código + institución; ID estable. Reimportar actualiza el registro
existente sin duplicarlo ni cambiar su ID. Una colisión de ID se rechaza.
Duplicados dentro del archivo usan la primera fila válida. La simulación realiza
validación/escrituras dentro de una transacción que se revierte antes de terminar.
La ejecución normal confirma juntas las filas válidas; las inválidas se reportan
con fila y motivo. Un fallo de DB revierte toda la transacción.

Salida JSON con `aceptadas` (nuevas), `existentes`, `rechazadas`, `filas` y
`simulacion`. En simulación los contadores son proyectados, no filas persistidas.
Códigos de salida: 0 sin rechazo; 1 con filas rechazadas (las válidas sí se
confirman en ejecución normal); 2 fallo de archivo/configuración/DB.
La muestra compartida produce 4 aceptadas y 1 rechazada sin fuente; al repetir,
0 aceptadas, 4 existentes y 1 rechazada. Por eso devuelve código 1 esperado.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/salud
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/plazas?ugel=UGEL-DEMO-A&pagina=1'
Invoke-RestMethod http://127.0.0.1:8000/api/v1/plazas/demo-001
```

El listado aplica vigencia con la fecha actual de America/Lima y ordena por
publicación descendente, desempate por ID; página fuera del rango conserva total
y devuelve lista vacía. `ugel=` es un filtro vacío literal y no equivale a omitirlo.
El detalle conserva plazas públicas vencidas/cerradas; privadas/inexistentes dan 404.
Los tests fijan `2030-01-15`; la API no fuerza esa fecha ni oculta fallos con fixtures.

## Integración documental

Contrato interno: [`rag-interface.md`](../../docs/api/rag-interface.md).
Henry mantiene `willakuy_rag.retrieval`, `buscar` asíncrono y `RagUnavailableError`.
Instalar su paquete por dependencia local cuando tenga manifiesto y acordar con él
una fábrica síncrona sin argumentos que construya su proveedor configurado.
Este mecanismo de composición del backend no renombra la interfaz `buscar`.

```powershell
# Sustituir el nombre por la fábrica REAL acordada con Henry; no existe aún en esta rama.
$env:WILLAKUY_RAG_FACTORY='willakuy_rag.retrieval:nombre_de_fabrica_acordado'
```

La fábrica se carga una vez por proceso, después de validar la primera consulta,
en un hilo para no bloquear el event loop. Si falla su carga, otra solicitud puede
reintentar. Sin configuración/paquete/modelo devuelve 503, sin resultados simulados;
las consultas de plazas siguen independientes. `ValueError` del método → 422;
`RagUnavailableError` → 503; salida incompatible/incompleta/exceso de resultados →
503. Errores inesperados → 500 uniforme sin detalles internos.
El proveedor administra sus recursos internos; confirmar su ciclo de vida con Henry
al integrar. No se han validado recuperación ni embeddings reales en esta rama.

Las entradas inválidas conservan el schema `Error`. Parámetros repetidos dan 422
en las cinco rutas; parámetros desconocidos únicos se ignoran como en el mock,
sin introducir nuevos filtros. `consulta` conserva el texto recibido.

Flutter web puede configurar su origen exacto con `WILLAKUY_CORS_ORIGINS`, separado
por comas si necesita varios. Sin variable, no se habilita CORS. No usar `*`.

## Verificación

Sin PostgreSQL, ejecutar solo tests del contrato/adaptador:

```powershell
uv run --locked pytest -m 'not postgres' -q
uv run --locked ruff check src tests migrations
uv run --locked ruff format --check src tests migrations
```

Para la suite completa, usar una DB **nueva, vacía y dedicada**, con nombre que
termine en `_test`; nunca apuntar a una base institucional o de desarrollo con datos.
La suite rechaza bases que ya contienen tablas; no borra tablas preexistentes.
Aplica Alembic desde cero y trunca solo `plaza` entre escenarios propios. Conserva
las tablas al finalizar; para repetir, preparar otra DB vacía.

```powershell
$env:WILLAKUY_TEST_DATABASE_URL='postgresql+psycopg://willakuy:local-example@127.0.0.1:5432/willakuy_s1_test'
uv run --locked pytest -q
```

Si falta la variable, los tests marcados `postgres` fallan explícitamente; no
simulan PostgreSQL ni se cuentan como aprobados mediante saltos silenciosos.
Las pruebas validan el OpenAPI formal y sus ejemplos, las respuestas HTTP contra
sus schemas, errores/validación, privacidad, vigencia, paginación, transacciones,
simulación y reingesta. Los dobles RAG existen únicamente en `tests/`.

Para Jonathan: incorporar estos comandos al CI con PostgreSQL 16 al integrar el
módulo. Para Henry: revisar empaquetado/fábrica/ciclo de vida, tablas y migraciones
documentales antes de cerrar 2.1/2.2/2.4. Revisiones y aceptación del producto no
se sustituyen por los resultados de tests aislados.

La instalación actual emite una advertencia de deprecación de Starlette por el
uso de httpx en TestClient; las versiones están fijadas y no se oculta la advertencia.

Referencias técnicas usadas: [errores FastAPI](https://fastapi.tiangolo.com/tutorial/handling-errors/),
[dialecto psycopg de SQLAlchemy](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#psycopg),
[lock y sincronización uv](https://docs.astral.sh/uv/concepts/projects/sync/).
