# Design

## Context

Ver `proposal.md` para la motivación. Base observada: `main` en `c57fe26`.
`plazas.py` ya proporciona consultas SQL parametrizadas de catálogos/listado/detalle
y cálculo diario en Lima. `schemas.py` define las representaciones públicas; el
HTTP no expone `publica`. Las cinco rutas están verificadas por tests de contrato.
No existen módulos de asistente conversacional ni autenticación de mensajes.

El workspace de la raíz instala backend y RAG juntos. El runner
`tecnologia.infra.test_python` exige PostgreSQL 16 y crea DB temporales propias.
La CI existente descubre tests de backend automáticamente. No hace falta añadir
un framework de agentes ni un servicio HTTP para esta herramienta.

## Goals / Non-Goals

**Goals:** entregar a Henry una llamada Python asíncrona, con entrada estructurada,
salida verificable y control operativo que delegue la consulta a las funciones SQL
existentes. Aceptar esa llamada con DB real sin depender del grafo conversacional.

**Non-Goals:** ejecutar preguntas libres, SQL generado, autenticación de usuarios,
mensajes públicos, memoria, herramientas de escritura, cambios al importador,
nuevos filtros, generación documental o migraciones. Las decisiones de acceso de
un canal público se especificarán con ese canal, no se infieren de esta herramienta.

## Decisions

### 1. Fachada interna dentro del backend

Crear `asistente_sql.py` en `willakuy_backend`, con entrada pública propuesta
`HerramientaSqlAsistente` y método `async ejecutar(solicitud)`. Recibe un Engine
gestionado por la composición del backend; no toma una Session activa del llamador.
La fábrica de composición usa configuración del operador, no parámetros del LLM.
Contrato a documentar durante implementación en `docs/api/asistente-sql-interface.md`.

La ejecución SQL síncrona se despacha mediante un hilo; la sesión se crea, usa y
cierra dentro de ese hilo. No se comparten sesiones entre tareas. El Engine sigue
perteneciendo a quien lo creó y se dispone al terminar su ciclo de vida, no al
terminar cada consulta. No importar FastAPI, LangGraph ni RAG desde el módulo.

Alternativas: un endpoint nuevo añade acceso/autenticación fuera del alcance
elegido; una llamada HTTP interna duplica validación/transporte; duplicar SQL en
el futuro grafo permite divergir la vigencia. La fachada reutiliza S1 directamente.

### 2. Entrada cerrada y tipada antes de tocar DB

Usar una unión discriminada por `operacion`, con Pydantic ya instalado,
`extra=forbid` y tipos estrictos. Operaciones propuestas:

| Operación | Campos adicionales permitidos | Valor por defecto |
|---|---|---|
| `catalogos` | Ninguno | — |
| `listar` | `ugel`: string de 0–200 caracteres o null; `pagina`: int estricto 1–1000 | UGEL ausente/null: sin filtro; página 1 |
| `detalle` | `id`: string de 1–200 caracteres, obligatorio | — |

Ejemplos: `{"operacion":"catalogos"}`,
`{"operacion":"listar","ugel":"UGEL-DEMO-A","pagina":1}` y
`{"operacion":"detalle","id":"demo-001"}`.
No aceptar campos extra como SQL, tabla, orden, límite de filas, estado, fecha,
habilitación, timeout, credenciales o resultados. Una cadena con sintaxis SQL
en una UGEL válida se trata como valor literal parametrizado, no como sentencia.
No normalizar silenciosamente la UGEL vacía ni convertir `true`, `"1"` o `1.0`
en una página. El reloj procede del backend y solo se inyecta desde tests.

Los límites de página y longitud son decisiones propuestas para controlar esta
interfaz interna, no cambios al HTTP. Henry revisa su compatibilidad antes de
conectarla al grafo. No se necesitan credenciales LLM para implementarlos/probarlos.

### 3. Habilitación operativa sin alterar el arranque HTTP

Añadir un objeto de configuración específico en `config.py`, separado de
`Settings` usado por FastAPI, leído solo al construir la herramienta:

- `ASISTENTE_SQL_HABILITADO`: ausente equivale a `false`; solo literales exactos
  `true` o `false`. Un valor distinto es error explícito de configuración.
- `ASISTENTE_SQL_STATEMENT_TIMEOUT_MS`: ausente equivale a 3000; entero decimal
  entre 100 y 10000. Valores vacíos o inválidos fallan sin imprimirlos.
- Se reutiliza el Engine PostgreSQL ya configurado; no otra URL de DB ni clave LLM.

Orden por invocación: generar UUID → validar solicitud → comprobar habilitación
→ ejecutar. Por eso la entrada inválida tiene respuesta estable aun deshabilitada;
una entrada válida deshabilitada no crea conexiones. El control es operativo en
composición confiable, no un sistema de identidad/autenticación entre usuarios.

Alternativa: habilitar siempre simplifica código, pero no permite al operador
detener el consumo interno sin afectar API. Usar un flag de solicitud permitiría
que el mismo consumidor lo eluda. Separar configuración evita que una variable
específica de la herramienta cambie el arranque de las rutas HTTP existentes.

### 4. Una transacción de solo lectura por invocación

Abrir una Session del Engine dentro del hilo y una transacción explícita.
Establecer `SET TRANSACTION READ ONLY` antes de la consulta de datos, y configurar
`statement_timeout` local a la transacción con valor parametrizado del operador.
No interpolar texto del consumidor en esos comandos. Ejecutar una sola operación
de negocio: listado contiene count y selección, como S1. Cerrar Session siempre;
si hay fallo, rollback antes de devolver la conexión al pool.

El límite es **por sentencia**, no una promesa de tiempo total de la invocación:
listado contiene dos consultas, y adquisición/conexión tienen sus propios límites
del Engine. No añadir reintentos automáticos ni cancelación ficticia de hilos.
Las opciones locales se restablecen al finalizar la transacción. Comprobar esto
con SQL real y un timeout real, no con un temporizador simulado del adaptador.

Reutilizar `plazas.catalogos`, `plazas.listar` y `plazas.detalle` con la fecha
obtenida de `plazas.hoy_lima`. No aceptar overrides de reloj desde la solicitud.
Preservar el detalle histórico público y las reglas HTTP de S1.

Alternativa: un usuario DB exclusivamente lector sería una segunda defensa útil
del despliegue, pero exigiría cambios de roles/secretos fuera de esta entrega.
La transacción read-only protege el contexto de la herramienta sin ampliar permisos
ni modificar las credenciales del importador o migrador. Tampoco sustituye las
reglas de acceso del eventual canal público.

### 5. Resultado estructurado independiente de HTTP

Contrato propuesto de versión `1`, como unión éxito/error:

```json
{
  "version": "1",
  "origen": "SQL",
  "id_solicitud": "UUID-generado-internamente",
  "ok": true,
  "operacion": "listar",
  "datos": {"total": 0, "pagina": 1, "tamano": 20, "plazas": []}
}
```

En error: mismos `version`, `origen`, `id_solicitud`, `ok:false` y
`error:{codigo,mensaje}`. No incluir `datos` ni devolver el contenido original
de la solicitud. En éxito, `datos` es `Catalogos`, `ListadoPlazas` o `Plaza`
según la operación, serializados con los schemas públicos ya existentes.
`origen:SQL` identifica la herramienta, no afirma que un error contenga evidencia.

| Condición | Código interno |
|---|---|
| Solicitud inválida | `ENTRADA_INVALIDA` |
| Solicitud válida y flag apagado | `HERRAMIENTA_DESHABILITADA` |
| Detalle inexistente/privado | `NO_ENCONTRADO` |
| Cancelación de sentencia por timeout | `TIEMPO_AGOTADO` |
| Conexión, disponibilidad o error PostgreSQL esperado | `SERVICIO_NO_DISPONIBLE` |
| Fallo inesperado de programación/salida | `ERROR_INTERNO` |

Detectar cancelación de PostgreSQL por el SQLSTATE de la excepción, sin comparar
mensajes traducidos. Los fallos se transforman a mensajes fijos, sin credenciales,
SQL, tracebacks ni salida del driver. No registrar solicitud/argumentos/resultados
de la herramienta ni texto libre del usuario. Si se registra diagnóstico, limitarlo
a ID generado, operación validada y código interno. No se crea una tabla de trazas.

Alternativa: devolver códigos HTTP acoplaría un consumidor Python al transporte;
devolver `[]` ante DB caída ocultaría un fallo operativo. El resultado distingue
éxito vacío de error y deja la traducción al futuro consumidor.

### 6. Pruebas y aceptación sin esperar al asistente

Añadir tests propios de modelos/configuración y herramienta, sin modificar casos
del evaluador de Elio o motor de Henry. Los tests unitarios pueden usar contadores
o dobles para demostrar cero conexiones cuando se rechaza/deshabilita; la aceptación
crea plazas sintéticas y ejecuta las tres operaciones en PostgreSQL 16/pgvector.

Usar el mecanismo de DB temporales existente. Preferir un fixture independiente
con DB propia para los tests de la herramienta, aplicando Alembic desde cero;
integrarlo al runner existente si necesita otro URL de test. Coordinar con Jonathan
cualquier modificación del runner compartido; no reutilizar una DB institucional.

Comprobar con DB real: consulta vacía/válida, fecha límite en Lima, privacidad,
fuente, paginación/orden, inyección como valor literal, transacción read-only,
cancelación por timeout y consulta posterior correcta, aislamiento de sesiones y
rollback. Congelar reloj únicamente en tests. Asegurar con consultas antes/después
que el contexto de solo lectura no altera registros.

Ejecutar regresión de backend y contrato HTTP. La CI actual ya descubre esos tests;
si cambia el runner, confirmar que sigue ejecutando las suites reales existentes.
La aceptación de esta capacidad no exige que Henry haya implementado un grafo;
un llamador Python de pruebas basta con DB real. No se declara terminado el
asistente conversacional ni se exige modificar Flutter para aceptar este cambio.

## Risks / Trade-offs

- [Confundir flag con autenticación] → Documentar su alcance interno y bloquear
  cualquier endpoint público nuevo en este cambio.
- [Dos implementaciones de vigencia] → Invocar el servicio actual de plazas y
  comparar respuestas internas/HTTP sobre las mismas filas y fecha de prueba.
- [Timeout simulado que deja SQL ejecutándose] → Usar timeout PostgreSQL local
  y comprobar cancelación real, rollback y recuperación de la conexión.
- [Cambiar controles de otras consultas del pool] → Opciones locales de transacción
  y Session exclusiva dentro del hilo; probar llamada posterior y concurrencia.
- [Tarea supera una rama corta] → Separar contrato/modelos y adaptador/aceptación
  en entregas pequeñas; estimar con disponibilidad real, sin cerrar casillas parciales.
- [Solo hay PostgreSQL 18 en el equipo de Juan] → Unitarias pueden avanzar;
  aceptación requiere el entorno 16/pgvector reproducible ya definido, sin presentarlo
  como comprobado si no se ejecuta localmente o en CI.

## Migration Plan

No cambia el esquema ni los registros. Implementar en la rama corta del cambio,
documentar configuración/contrato, ejecutar pruebas y solicitar revisión de Henry;
Jonathan revisa opciones de operación y cualquier ajuste del runner.
Desplegar con la herramienta deshabilitada por defecto. Su consumidor posterior
debe habilitarla explícitamente y acordar su composición. Rollback: deshabilitarla
o revertir el código del módulo, sin tocar datos ni migraciones de S1.

## Open Questions

- Fecha de revisión de Henry y disponibilidad de Jonathan para comprobar entorno;
  no impiden construir la herramienta ni cambian el contrato especificado.
- La tarea posterior que conectará el grafo definirá acceso del canal, presupuesto,
  interpretación y traducción de errores al usuario. No forman parte de esta entrega.
