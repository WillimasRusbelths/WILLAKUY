# Backend WILLAKUY

## Preparación documental S2

El backend inicia en su lifespan una tarea para crear el proveedor fuera del event
loop y ejecutar `preparar()`. SQL y `/api/v1/salud` siguen independientes. Durante
preparación/fallo, búsqueda y `GET /api/v1/documentos/disponibilidad` devuelven 503
seguro; entrada inválida conserva 422. Con modelo listo, disponibilidad comprueba
almacenamiento en cada llamada y responde 200 incluso con corpus vacío.

La fábrica se ejecuta una sola vez por lifespan; GET no reintenta ni precalienta.
Modelo ausente/alterado: corregir artefactos/configuración y reiniciar API.
DB caída: restaurar DB y volver a comprobar sin recargar el modelo residente.
Al cerrar se rechazan nuevos trabajos y se espera la tarea antes de liberar el
Engine. Cancelar un await no cancela un hilo de carga; el runner operativo conserva
su terminación de proceso acotada. Cada worker tiene su modelo; S2 prevé uno CPU.

Contrato y acuerdo comunicado: [interfaz RAG](../../docs/api/rag-interface.md).
La combinación temporal con H1 (`d78ff91`) y H2 (`752a70c`) de Henry aprobó
264 pruebas y 45 subcasos con DB/E5 reales el 2026-10-27; evidencia en
[entrega S2 de Juan](../../docs/00-gestion/entrega-juan-s2.md). Los PR #15/#16
de Henry ya se integraron en main y esta rama; se repite la CI del PR #18.
Un motor S1 sin esos métodos queda indisponible.
Los tests controlados de preparación se distinguen de esa aceptación real.

Pruebas aisladas (selección parcial explícita):

```bash
uv run --no-sync pytest tecnologia/backend/tests -m 'not postgres' -q
```

La regresión real usa el runner completo indicado abajo. No publicar la entrega
como aceptada hasta probar H1/H2 reales; esperar disponibilidad antes de buscar,
sin GET de búsqueda manual para calentar el proceso de aceptación.

## Herramienta interna de consulta SQL

La interfaz para el futuro asistente se documenta en
[`asistente-sql-interface.md`](../../docs/api/asistente-sql-interface.md).
El cambio `herramienta-sql-asistente` añade una interfaz Python de catálogos,
listado y detalle, sin ampliar OpenAPI. Usa el workspace/lockfile de la raíz.

Configuración propia del operador, separada de `Settings` HTTP:

- `ASISTENTE_SQL_HABILITADO`: literal `true`/`false`, defecto `false`.
- `ASISTENTE_SQL_STATEMENT_TIMEOUT_MS`: entero decimal 100–10000, defecto 3000.

La configuración se lee al construir la herramienta; no permite habilitarla
desde una solicitud ni modifica `/api/v1/salud`. No añade claves LLM ni otra
URL de DB. Los valores inválidos fallan sin imprimir el valor recibido.

## Backend integrado

FastAPI con consultas SQL de plazas, importación CSV y adaptador del paquete
RAG instalado. Forma parte del workspace Python de la raíz; no mantiene un
entorno ni lockfile independiente.

La [guía vigente](../../docs/00-gestion/arranque-s1.md) contiene instalación,
Compose, migraciones, ingestas, arranque y pruebas. Los resultados están en
[el cierre de S1](../../docs/00-gestion/cierre-s1.md).

Desde la raíz, con Python 3.12 y uv 0.12.23:

```bash
uv sync --locked --all-packages --group acceptance
uv run --no-sync python -m tecnologia.infra.test_python
```

El runner exige `WILLAKUY_TEST_ADMIN_URL` y `RAG_TEST_MODEL_MANIFEST`, crea sus
propias bases PostgreSQL 16 y ejecuta pruebas con pgvector/modelo reales.
Para desarrollo aislado sin DB/modelo se puede seleccionar explícitamente
`uv run --no-sync pytest tecnologia/backend/tests -m 'not postgres' -q`.

Fábrica configurada: `willakuy_rag.retrieval:crear_retriever`. Alembic mantiene
una sola cadena: `0001_plazas` → `0002_corpus_rag`. El proveedor no crea tablas
al consultar. El backend devuelve 422 por entrada inválida y 503 por DB/modelo
no disponibles, conservando el contrato de errores sin respuestas ficticias.

## Construcción independiente S3 — J2

Esta rama añade `POST /api/v1/documentos/responder` según el
[contrato J1](../../docs/api/respuesta-documental-interface.md), junto con schemas,
OpenAPI y CORS GET/POST para los orígenes configurados. El motor real H1/H2 de
Henry todavía no está publicado; no se presenta generación real como entregada.

La composición usa `create_app(settings, respuesta_factory=...)`. Es una frontera
del backend para conectar posteriormente el adaptador del servicio público de
Henry, no una fábrica atribuida a `willakuy_rag`. La fábrica debe devolver un
servicio con métodos async `responder(consulta, fuentes)` y `cerrar()`; responder
devuelve la forma HTTP completa de J1. El backend valida eco, estructura, citas
y fuentes contra su mapa recuperado. Prompt, selección del contexto de 6000 bytes,
transporte de 20 s/64 KiB y perfil siguen siendo responsabilidad de H1/H2/H3.
Esos métodos del adaptador deben conciliarse con la interfaz real al publicarse H1.

`WILLAKUY_LLM_ENABLED` solo habilita composición con el literal `true`; ausente
o cualquier otro valor mantiene generación desactivada. Sin fábrica compatible
se conserva el arranque: corpus vacío da abstención sin inferencia; con evidencia
devuelve 503 y fuentes verificadas. No hay proveedor ficticio ni descarga automática.
No se añaden variables de URL/modelo ni dependencias HTTP antes de conectar H1/H2.

El POST toma un cupo por proceso sin cola y responde dentro de un plazo de 25 s
cuando el event loop está disponible. Una recuperación tardía no inicia inferencia
ni publica éxito; el cupo permanece ocupado hasta que termina el trabajo observado.
Se conservan las tareas tras cancelación/plazo HTTP, evitando olvidar hilos RAG;
el cierre las espera antes de cerrar servicio y liberar Engine. Un trabajo bloqueado
puede requerir terminación operativa acotada del proceso, como en S2. El plazo HTTP
no demuestra cancelación del cómputo dentro de un proveedor externo.

Pruebas independientes (proveedores controlados solo en tests):

```bash
uv run --no-sync pytest tecnologia/backend/tests -m 'not postgres' -q
```

La regresión PostgreSQL/E5 añade al ciclo real existente la abstención vacía, el
modo degradado con fuentes auténticas y continuidad de SQL con LLM desactivado.
Requiere ejecutar el runner completo indicado arriba; una selección sin PostgreSQL
no acredita esos escenarios ni aceptación generativa S3.
