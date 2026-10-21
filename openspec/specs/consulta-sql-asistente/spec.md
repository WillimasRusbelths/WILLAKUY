# consulta-sql-asistente Specification

## Purpose

Permitir que un consumidor interno del asistente consulte plazas públicas desde
SQL con argumentos estructurados, controles de operación y resultados verificables,
sin delegar al modelo la elección de consultas ni la creación de registros.

## Requirements

### Requirement: Operaciones internas permitidas
La herramienta SHALL aceptar solo consultar catálogos de UGEL, listar plazas y
consultar detalle por ID público. SHALL rechazar argumentos desconocidos, tipos
incorrectos y operaciones no permitidas antes de acceder a DB. No SHALL aceptar
SQL, tablas, estado, fecha actual ni resultados proporcionados por el llamador.

#### Scenario: Operación y argumentos válidos
- **WHEN** un consumidor interno solicita listar con UGEL string opcional y página entera válida
- **THEN** la herramienta acepta solo esos argumentos y ejecuta la consulta parametrizada correspondiente

#### Scenario: Instrucciones en lugar de argumentos permitidos
- **WHEN** la solicitud incluye un campo SQL, tabla, fecha, instrucción libre o una operación de escritura
- **THEN** devuelve ENTRADA_INVALIDA sin abrir conexión ni ejecutar consultas

#### Scenario: Tipos y límites inválidos
- **WHEN** la página es booleano, string, menor que uno o mayor que mil, o el ID no es un string de 1 a 200 caracteres
- **THEN** devuelve ENTRADA_INVALIDA sin consultar DB ni convertir silenciosamente el tipo

### Requirement: Habilitación explícita de la herramienta
La herramienta SHALL estar deshabilitada por defecto y SHALL permitir habilitarla
solo mediante configuración del operador. La solicitud del consumidor no SHALL
modificar esa configuración. Deshabilitar la herramienta no SHALL deshabilitar
las rutas HTTP existentes ni cambiar la definición de salud de DB.

#### Scenario: Herramienta no habilitada
- **WHEN** llega una solicitud estructuralmente válida y el operador no habilitó la herramienta
- **THEN** devuelve HERRAMIENTA_DESHABILITADA sin abrir conexión y las rutas HTTP siguen operativas

#### Scenario: Configuración inválida
- **WHEN** la habilitación o el límite de tiempo del operador no cumplen su formato o rango documentado
- **THEN** la construcción/configuración de la herramienta falla explícitamente sin imprimir valores secretos ni aplicar un valor permisivo

### Requirement: Datos de plazas procedentes de SQL
La herramienta SHALL obtener resultados mediante las consultas de plazas vigentes,
detalle público y catálogos de S1, preservando fuente, campos y fecha America/Lima.
La respuesta SHALL identificar SQL como origen. No SHALL inventar registros,
completar enlaces ni sustituir los filtros o resultados ante ausencia de coincidencias.

#### Scenario: Listado con fecha límite
- **WHEN** existen plazas públicas vigentes con cierre igual a hoy, vencidas y privadas
- **THEN** el listado incluye la de cierre igual a hoy, excluye vencidas/privadas y devuelve campos y fuentes iguales a los registros SQL

#### Scenario: Filtro desconocido o vacío
- **WHEN** una UGEL literal, incluida la cadena vacía, no tiene plazas vigentes coincidentes
- **THEN** devuelve éxito con total cero y lista vacía sin omitir ni ampliar el filtro

#### Scenario: Paginación controlada
- **WHEN** se solicita una página válida sin filas dentro de un conjunto de coincidencias
- **THEN** devuelve éxito con el total real, página solicitada, tamaño veinte y lista vacía; el listado conserva orden por publicación descendente e ID

#### Scenario: Catálogo disponible
- **WHEN** se solicita el catálogo y hay plazas públicas y privadas con distintas UGEL
- **THEN** devuelve los valores distintos y ordenados de UGEL de registros públicos, sin introducir valores procedentes únicamente de registros privados

### Requirement: Privacidad y detalle histórico compatibles
La herramienta SHALL permitir detalle de plazas públicas vencidas/cerradas con
su estado actual y fuente. Para ID privado o inexistente SHALL responder
NO_ENCONTRADO con la misma estructura y mensaje. No SHALL exponer el campo
interno de visibilidad ni datos de plazas privadas.

#### Scenario: Detalle de plaza pública vencida
- **WHEN** una plaza almacenada VIGENTE tiene fecha de cierre anterior a hoy y es pública
- **THEN** el detalle la representa VENCIDA sin alterar su fila; una CERRADA explícita conserva CERRADA

#### Scenario: ID privado o inexistente
- **WHEN** se consulta cualquiera de esos IDs
- **THEN** devuelve NO_ENCONTRADO sin indicar cuál de las dos condiciones ocurrió

### Requirement: Operación de solo lectura y recursos acotados
Cada invocación habilitada SHALL ejecutar una transacción PostgreSQL de solo lectura,
con límite de tiempo por sentencia y conexión propia liberada al terminar. El límite
por sentencia SHALL ser configurable entre 100 y 10000 ms, con defecto de 3000 ms.
El llamador no SHALL cambiarlo. Un fallo SHALL revertir la transacción.

#### Scenario: Intento de escritura en el contexto de consulta
- **WHEN** una operación intenta modificar una fila dentro de la transacción de la herramienta
- **THEN** PostgreSQL rechaza la escritura, la herramienta informa fallo y los datos permanecen iguales

#### Scenario: Sentencia excede el tiempo permitido
- **WHEN** una sentencia de la invocación supera el límite configurado
- **THEN** se cancela y devuelve TIEMPO_AGOTADO sin resultados parciales; una consulta posterior puede utilizar una conexión válida

#### Scenario: Ejecuciones simultáneas
- **WHEN** dos consumidores invocan la herramienta concurrentemente
- **THEN** cada ejecución usa su propia sesión/transacción sin compartir resultados ni contaminar la configuración de otras operaciones

### Requirement: Resultado estructurado y errores seguros
Toda invocación SHALL devolver un resultado con versión de contrato, origen SQL,
ID de solicitud generado por la herramienta y éxito con datos o fallo con error,
nunca ambos. Los errores SHALL distinguir ENTRADA_INVALIDA,
HERRAMIENTA_DESHABILITADA, NO_ENCONTRADO, TIEMPO_AGOTADO y
SERVICIO_NO_DISPONIBLE; los fallos inesperados SHALL usar ERROR_INTERNO sin detalles.

#### Scenario: DB no disponible
- **WHEN** DB está detenida, rechaza conexión o falla una consulta habilitada
- **THEN** devuelve SERVICIO_NO_DISPONIBLE sin datos, URL, SQL, credenciales ni mensaje original del driver

#### Scenario: Resultado vacío frente a error
- **WHEN** una consulta válida no encuentra coincidencias, o la misma consulta falla por indisponibilidad de DB
- **THEN** el primer caso es éxito vacío y el segundo error sin datos, con IDs de solicitud distintos

#### Scenario: Excepción inesperada
- **WHEN** ocurre un error de programación no clasificado en la herramienta
- **THEN** devuelve ERROR_INTERNO sin texto de la excepción ni contenido de la solicitud en salida o logs

### Requirement: Integración independiente y compatibilidad de S1
La herramienta SHALL poder consumirse desde Python sin servidor HTTP, LLM,
LangGraph ni motor documental. No SHALL añadir rutas HTTP ni modificar schemas
o comportamiento de los cinco endpoints existentes. Su aceptación SHALL usar
PostgreSQL 16/pgvector real; los dobles solo SHALL existir en tests.

#### Scenario: Uso sin asistente conversacional instalado
- **WHEN** un consumidor de prueba invoca la herramienta con argumentos estructurados y DB real
- **THEN** obtiene catálogos/listado/detalle válidos sin ejecutar HTTP, generación ni embeddings

#### Scenario: Regresión del contrato HTTP
- **WHEN** se incorpora la herramienta con la configuración por defecto o habilitada
- **THEN** el inventario de rutas y schemas HTTP permanece compatible y pasan sus escenarios existentes
