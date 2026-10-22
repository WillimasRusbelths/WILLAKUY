# Spec Delta

## ADDED Requirements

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
