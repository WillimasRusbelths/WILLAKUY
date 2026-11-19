# desarrollo-reproducible Specification

## Purpose

Permitir que cualquier integrante reproduzca el entorno y compruebe su disponibilidad
sin depender de procesos o configuración privada de otro integrante.

## Requirements

### Requirement: Construcción independiente con contratos compartidos
El repositorio SHALL versionar contrato HTTP, interfaz de recuperación y fixtures
sintéticas identificadas antes de integrar proveedores. SHALL permitir probar
consumidores aisladamente; dobles y mock local SHALL quedar fuera del producto.
La actualización de Overleaf no SHALL bloquear construcción. La aceptación de
recuperación y del recorrido completo SHALL ejecutar DB/modelo/API reales.

#### Scenario: Proveedor todavía pendiente
- **WHEN** un integrante construye cliente, adaptador o evaluador antes de que exista el motor
- **THEN** usa el contrato y ejemplos compartidos para probar su componente sin presentar ese resultado como integración real

#### Scenario: API de ejemplo identificada
- **WHEN** se inicia el servidor de fixtures desde el clon
- **THEN** escucha en loopback, identifica respuestas como sintéticas y permite comprobar casos normales, vacíos y fallos sin ejecutar SQL ni embeddings

### Requirement: Arranque desde un clon limpio
El proyecto SHALL proporcionar instrucciones versionadas para iniciar API, base
de datos y cliente web desde un clon limpio, con versiones de herramientas y
configuración de ejemplo sin credenciales reales.

#### Scenario: Reproducción por un compañero
- **WHEN** un integrante distinto del autor sigue la guía desde un clon limpio
- **THEN** inicia los componentes y completa una consulta de plaza y una recuperación documental de referencia

#### Scenario: Falta configuración obligatoria
- **WHEN** se inicia la API sin una configuración indispensable
- **THEN** informa qué configuración falta sin imprimir secretos y no comunica disponibilidad falsa

### Requirement: Salud verificable
La API SHALL exponer una comprobación de salud que informe si puede consultar la
base de datos; SHALL devolver un estado de indisponibilidad cuando no pueda hacerlo.

#### Scenario: Base disponible
- **WHEN** se solicita salud y la consulta de comprobación a la base funciona
- **THEN** responde HTTP 200 e informa disponibilidad

#### Scenario: Base no disponible
- **WHEN** se solicita salud y la base está detenida o rechaza la conexión
- **THEN** responde HTTP 503 sin filtrar la cadena de conexión y no informa estado saludable

### Requirement: Validación automática del código incorporado
Cada PR de implementación SHALL ejecutar las comprobaciones aplicables del código
incorporado y mostrar su resultado; un fallo SHALL impedir considerarlo terminado.

#### Scenario: Prueba funcional falla
- **WHEN** falla una prueba de un comportamiento incorporado en un PR
- **THEN** la ejecución informa fallo y el equipo mantiene la tarea pendiente hasta corregir o resolver su causa

### Requirement: Disponibilidad documental diferenciada
La API SHALL ofrecer una comprobación documental distinta de su salud SQL.
SHALL declarar disponibilidad solo con modelo preparado y almacenamiento
documental consultable compatible, incluso si el corpus está vacío. Durante
preparación o fallo SHALL responder indisponibilidad sin iniciar cargas por búsqueda.

#### Scenario: Modelo en preparación
- **WHEN** se consulta disponibilidad documental o se realiza una búsqueda válida mientras el modelo se prepara
- **THEN** responde HTTP 503 con el error seguro existente y no hace esperar esa búsqueda a la carga de pesos

#### Scenario: Modelo preparado y corpus consultable
- **WHEN** la preparación terminó y se puede comprobar el almacenamiento documental compatible
- **THEN** la comprobación responde HTTP 200 con estado disponible aunque el corpus no tenga documentos activos

#### Scenario: Modelo listo pero almacenamiento no disponible
- **WHEN** el modelo está preparado pero DB, migraciones documentales o firma del corpus no permiten consultar
- **THEN** la comprobación documental responde 503 sin datos privados ni disponibilidad falsa

#### Scenario: Validación independiente de disponibilidad
- **WHEN** una búsqueda documental contiene parámetros inválidos o repetidos aunque el modelo no esté listo
- **THEN** conserva HTTP 422 y el schema de error existente sin convertir la entrada inválida en indisponibilidad

### Requirement: Consulta SQL independiente de la preparación documental
La preparación o fallo de E5 no SHALL bloquear la salud SQL, catálogos, listado,
detalle ni la herramienta SQL interna habilitada cuando DB está operativa.
SHALL conservar sus contratos, privacidad y vigencia. Una caída de DB SHALL
informarse como tal y no atribuirse automáticamente al modelo.

#### Scenario: E5 lento o fallido con DB disponible
- **WHEN** el modelo sigue preparando o falla y DB responde
- **THEN** salud SQL responde 200 y las consultas de plazas y la herramienta interna conservan sus respuestas verificadas

#### Scenario: DB se recupera con modelo residente
- **WHEN** DB deja de responder y luego vuelve sin reiniciar la API ni cambiar el corpus
- **THEN** salud y disponibilidad documental reflejan el fallo y la recuperación sin cargar E5 de nuevo ni alterar registros

### Requirement: Aceptación documental desde proceso frío y reinicio
La aceptación SHALL iniciar un proceso sin E5 residente, observar disponibilidad
y ejecutar su primera búsqueda real desde Flutter tras disponibilidad. SHALL
separar tiempo de preparación y latencia de consulta, repetir tras reinicio y
registrar fallos/recuperación sin precalentamiento manual ni omitir regresiones.

#### Scenario: Primera búsqueda desde disponibilidad
- **WHEN** se inicia la API nueva con DB/modelo reales e ingesta preparada en otro proceso
- **THEN** registra preparación y primera consulta por separado, conserva el presupuesto de 15 segundos del cliente y comprueba la página/cita esperada sin una búsqueda previa que caliente la API

#### Scenario: Reinicio de API
- **WHEN** se termina la API y se inicia un proceso nuevo sobre los mismos datos de pruebas
- **THEN** repite comprobación de disponibilidad y primera búsqueda, conservando consulta en Flutter y evidencia de un proceso distinto

#### Scenario: Fallo del modelo y recuperación operativa
- **WHEN** una API nueva usa un manifiesto ausente o alterado y después el operador restaura la configuración válida y reinicia
- **THEN** documenta 503 documental, continuidad SQL con DB disponible y posterior recuperación real, sin relajar validaciones

### Requirement: PostgreSQL de pruebas aislado y diagnóstico reproducible
La operación local SHALL identificar motor, contenedor, puerto y configuración
de PostgreSQL 16/pgvector antes de corregir disponibilidad. Las pruebas SHALL
usar bases temporales propias y no borrar volúmenes, datos ajenos ni reiniciar
servicios de otros proyectos para obtener una comprobación aprobada.

#### Scenario: Servidor local no responde
- **WHEN** falla la conexión al puerto configurado de pruebas
- **THEN** registra diagnóstico de motor/servicio/puerto sin publicar secretos, conserva el fallo separado del arranque de E5 y continúa las comprobaciones independientes

#### Scenario: Recuperación del servicio identificado
- **WHEN** el servicio aislado vuelve a responder y se ejecuta la suite real
- **THEN** verifica versión/extensión/migraciones en bases temporales propias y registra resultados sin modificar la base existente ni eliminar volúmenes

### Requirement: Respaldo y restauración reproducibles en un entorno aislado

El procedimiento SHALL generar un respaldo verificable de PostgreSQL y restaurar
esquema y datos en una base de prueba nueva con pgvector compatible. SHALL
registrar la revisión de Alembic, las versiones y el hash del respaldo.

#### Scenario: Restauración válida

- **WHEN** se restaura un respaldo válido en una base aislada nueva
- **THEN** el esquema, las plazas y los datos documentales están disponibles bajo la revisión registrada

#### Scenario: Respaldo inválido o destino ocupado

- **WHEN** el respaldo es inválido o el destino ya contiene datos
- **THEN** el procedimiento informa el fallo y conserva el estado original del origen y el destino

### Requirement: Verificación funcional de una base restaurada

El ensayo SHALL comprobar con API, PostgreSQL, E5 y Flutter reales la consulta
de plazas y las fuentes documentales restauradas, y registrar evidencia por caso.

#### Scenario: Recuperación de plaza y fuente desde el navegador

- **WHEN** se ejecutan los casos sintéticos acordados contra la base restaurada
- **THEN** el cliente muestra la plaza esperada y permite abrir la fuente asociada a la página y versión esperadas

#### Scenario: Exclusiones conservadas después de restaurar

- **WHEN** el respaldo contiene una versión anterior y documentos de otro corpus
- **THEN** la búsqueda desde el corpus principal recupera la versión activa y excluye los fragmentos ajenos
