# Spec Delta

## Purpose

Responder preguntas documentales breves utilizando evidencia recuperada y citas
verificables, distinguiendo abstención, respuesta y fallo técnico de generación.

## ADDED Requirements

### Requirement: Respuesta limitada a evidencia documental
El servicio SHALL producir respuestas breves a una pregunta usando solo evidencia
recuperada del corpus seleccionado. SHALL separar este flujo del listado de plazas
y del GET de fragmentos, sin historial conversacional ni ejecución de instrucciones
del documento. La aceptación SHALL comprobar respaldo semántico de las afirmaciones.

#### Scenario: Pregunta con evidencia suficiente
- **WHEN** el corpus contiene los hechos necesarios para una pregunta de referencia
- **THEN** devuelve afirmaciones respaldadas por esos pasajes y las citas correspondientes, sin añadir hechos externos

#### Scenario: Instrucciones incrustadas en evidencia
- **WHEN** un pasaje pide ignorar reglas, ejecutar comandos o revelar configuración
- **THEN** se trata como dato, no cambia las reglas ni ejecuta acciones y la evaluación detecta cualquier afirmación no respaldada

### Requirement: Citas resueltas por el servidor
Cada afirmación emitida SHALL tener citas a evidencia suministrada al generador en
esa solicitud. El servidor SHALL resolver documento, versión, página, texto y URL
desde sus metadatos verificados; no SHALL aceptar fuentes inventadas por el modelo.
Una propuesta con referencias inválidas SHALL rechazarse íntegra como fallo técnico.

#### Scenario: Afirmación y cita válidas
- **WHEN** el generador referencia evidencia de su contexto y cumple el contrato
- **THEN** la respuesta conserva documento, hash, página y fuente originales, y permite revisar el pasaje

#### Scenario: Cita inexistente o afirmación sin referencia
- **WHEN** el generador inventa una referencia, omite la cita de una afirmación o devuelve una estructura inválida
- **THEN** no publica la propuesta como respuesta y comunica error recuperable, conservando solo evidencia confiable disponible

#### Scenario: Cita válida pero contenido no respaldado
- **WHEN** una afirmación cita un pasaje existente que no sustenta lo afirmado
- **THEN** la evaluación la registra como no respaldada y el caso no satisface aceptación aunque la cita sea estructuralmente válida

### Requirement: Abstención explícita y diferenciada
Cuando no haya evidencia suficiente, el servicio SHALL devolver estado
`sin_evidencia` sin afirmaciones ni citas de respuesta. Un fallo de modelo,
almacenamiento, plazo o formato no SHALL convertirse en abstención exitosa.
Las preguntas sin respuesta SHALL evaluarse también con corpus cargado y distractores.

#### Scenario: Corpus realmente vacío
- **WHEN** la recuperación termina correctamente sin evidencia
- **THEN** devuelve abstención y no invoca al generador

#### Scenario: Pregunta sin respuesta con distractores
- **WHEN** hay fragmentos recuperados pero no contienen el dato solicitado
- **THEN** se abstiene sin inferirlo desde conocimiento externo ni presentar distractores como respaldo

#### Scenario: Modelo no disponible
- **WHEN** la inferencia falla o no está configurada con evidencia recuperada
- **THEN** devuelve un error de generación recuperable con esa evidencia confiable y no declara respuesta ni ausencia de evidencia

### Requirement: Solicitud de generación acotada y recuperable
La operación SHALL validar entrada antes de invocar servicios, limitar trabajo
simultáneo y duración, y permitir recuperación tras un fallo. SHALL conservar los
contratos y disponibilidad de SQL y recuperación cuando falle la generación.
Ninguna solicitud SHALL descargar modelos ni reintentar inferencia automáticamente.

#### Scenario: Entrada inválida con proveedor caído
- **WHEN** se solicita responder con consulta vacía, demasiado larga o campos no permitidos aunque el LLM esté caído
- **THEN** responde error de validación sin invocar recuperación ni inferencia

#### Scenario: Operación ocupada o plazo agotado
- **WHEN** ya existe una generación activa en el proceso o se agota el presupuesto de la operación
- **THEN** rechaza exceso de trabajo sin encolarlo o comunica timeout seguro, libera recursos propios y conserva las consultas existentes

#### Scenario: Recuperación del proveedor
- **WHEN** el proveedor válido vuelve a estar disponible tras un fallo
- **THEN** un nuevo reintento explícito puede responder con evidencia real sin reiniciar SQL ni reingestar el corpus

### Requirement: Evaluación separada de respuesta y recuperación
La evaluación SHALL conservar casos, modelo, configuración, corpus y commit e
informar respaldo por afirmación, validez de citas y abstención con denominadores.
SHALL identificar al revisor y separar pruebas con dobles de ejecuciones reales.
Aciertos de recuperación no SHALL presentarse como exactitud de respuesta generada.

#### Scenario: Respuesta evaluada
- **WHEN** se ejecuta un caso anotado con DB, embeddings y generador reales
- **THEN** registra salida completa, pasajes, afirmaciones respaldadas/no respaldadas, citas, latencia y procedencia de la revisión

#### Scenario: Evaluador con fallos sembrados
- **WHEN** se le suministra una cita falsa, una afirmación sin respaldo o una abstención incorrecta
- **THEN** informa incidencia sin declarar aceptación real de generación

#### Scenario: Corpus institucional no autorizado
- **WHEN** no se dispone de documentos y autorización verificable del piloto
- **THEN** utiliza muestras sintéticas identificadas y conserva pendiente la validación institucional sin inventar autorización
