# Spec Delta

## ADDED Requirements

### Requirement: Perfil de inferencia local verificable
La operación SHALL registrar identidad y licencia del generador, versión del
servidor, integridad de artefactos y configuración reproducible. SHALL descargar y
preparar el proveedor fuera de las solicitudes. Sin configuración válida, la
generación SHALL permanecer indisponible sin afectar SQL ni recuperación.

#### Scenario: Proveedor preparado explícitamente
- **WHEN** un integrante prepara el perfil fijado sobre un entorno propio
- **THEN** verifica identidad/integridad y documenta recursos, límites y comandos sin publicar pesos ni secretos

#### Scenario: Proveedor ausente o perfil incompatible
- **WHEN** no existe configuración compatible del LLM o no responde
- **THEN** la API conserva salud SQL y recuperación y comunica indisponibilidad específica de generación sin descargar ni usar ejemplos

### Requirement: Aceptación generativa con servicios reales
El cierre de generación SHALL comprobar el recorrido con cliente, API, DB,
embeddings y generador reales. SHALL distinguir preparación y tiempo de respuesta,
registrar límites y fallos y conservar las regresiones de S1/S2/SQL. Dobles o
aceptación parcial no SHALL sustituir la evidencia de generación real.

#### Scenario: Pregunta respondida y pregunta sin respuesta
- **WHEN** se ejecuta la aceptación con el perfil LLM fijado y el corpus de referencia
- **THEN** la web muestra respuesta/citas del caso respaldado y abstención del negativo anotado, con metadatos de la ejecución y revisión semántica

#### Scenario: Fallo y recuperación del LLM
- **WHEN** se interrumpe exclusivamente el proveedor de pruebas y después vuelve
- **THEN** comprueba error de generación, continuidad SQL/GET documental y reintento recuperado sin reingesta ni pérdida de consulta

#### Scenario: Solo regresión histórica aprobada
- **WHEN** la CI anterior aprueba recuperación pero no ejecuta el nuevo proveedor real
- **THEN** conserva ese resultado como regresión y mantiene pendiente la aceptación generativa

### Requirement: Evidencia de cierre de generación trazable
Cada entrega SHALL incluir pruebas y documentación de su componente. El cierre
SHALL contrastar resultados por tarea, conservar reportes generados y registrar
revisión real, bloqueos y autoría. La coordinación del checklist no SHALL sustituir
el desarrollo y evaluación asignados a su responsable.

#### Scenario: Publicación de una entrega
- **WHEN** un integrante propone integrar su tarea
- **THEN** aporta commit, comandos, resultados y límites, identificando pruebas aisladas y reales para actualizar el checklist con evidencia

#### Scenario: Entorno o modelo no viable
- **WHEN** no se consigue ejecución real dentro del perfil y capacidad acordados
- **THEN** registra el bloqueo y acuerda una corrección o cambio explícito de alcance sin marcar completada la función por usar dobles
