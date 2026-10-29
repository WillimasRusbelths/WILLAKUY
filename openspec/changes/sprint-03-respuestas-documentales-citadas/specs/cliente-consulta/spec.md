# Spec Delta

## ADDED Requirements

### Requirement: Presentación diferenciada de respuesta documental
El cliente SHALL distinguir respuesta generada, abstención y error de generación.
SHALL mostrar las citas junto a las afirmaciones y permitir revisar pasaje, página
y fuente. La evidencia recuperada sola no SHALL rotularse como respuesta generada.
Un error con evidencia confiable SHALL permitir revisarla sin ocultar el fallo.

#### Scenario: Respuesta con citas
- **WHEN** la operación Responder obtiene afirmaciones válidas con sus fuentes
- **THEN** presenta la respuesta y sus citas verificables sin ejecutar HTML, Markdown activo ni instrucciones del texto

#### Scenario: Abstención sin respuesta inventada
- **WHEN** el servidor devuelve estado sin_evidencia
- **THEN** explica que no encuentra evidencia suficiente y no muestra una respuesta anterior ni afirmaciones de ejemplo

#### Scenario: Generación fallida con evidencia disponible
- **WHEN** recibe error recuperable de generación y fuentes verificadas
- **THEN** muestra el error, permite revisar esas fuentes y ofrece reintento sin presentarlas como una respuesta generada

### Requirement: Coherencia de las dos operaciones documentales
Buscar evidencia y Responder SHALL compartir una guarda por pantalla mientras
haya una operación pendiente. El cliente SHALL conservar consulta y operación al
reintentar, descartar respuestas tardías y liberar controles tras éxito o fallo.
El presupuesto de respuesta nuevo no SHALL modificar los 15 segundos del GET existente.

#### Scenario: Doble envío o cambio de operación pendiente
- **WHEN** el usuario combina botón, teclado, reintento o cambio de operación durante una solicitud documental pendiente
- **THEN** solo se envía esa solicitud, mantiene consulta/operación visibles y no se mezclan respuestas anteriores

#### Scenario: Reintento con borrador distinto
- **WHEN** edita un borrador después de un fallo y pulsa Reintentar
- **THEN** restaura y envía una sola vez la consulta y operación originales, conservando citas verificables y el recorrido de plazas

#### Scenario: Timeout o pantalla descartada
- **WHEN** la operación agota su presupuesto o termina después de descartarse la pantalla
- **THEN** permite recuperación tras timeout e ignora la finalización tardía sin actualizar una pantalla descartada o una solicitud posterior
