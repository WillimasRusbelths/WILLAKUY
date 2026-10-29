# Spec Delta

## ADDED Requirements

### Requirement: Consulta documental sin envíos duplicados
El cliente SHALL mantener como máximo una búsqueda documental pendiente por
pantalla e impedir nuevos envíos por botón, teclado o reintento mientras termina.
SHALL comunicar la espera y liberar la interacción al completar o fallar la
solicitud, sin aumentar el timeout como única solución del arranque.

#### Scenario: Pulsaciones repetidas durante la espera
- **WHEN** el usuario pulsa Buscar varias veces o combina botón y envío por teclado con una búsqueda pendiente
- **THEN** se envía una sola solicitud y el cliente mantiene un indicador de espera sin permitir otro envío

#### Scenario: Búsqueda completa o falla
- **WHEN** la solicitud pendiente termina con resultados, vacío o error incluido timeout
- **THEN** finaliza la espera y vuelve a habilitar la interacción correspondiente sin conservar un bloqueo indefinido

### Requirement: Correspondencia entre consulta y resultados
El cliente SHALL asociar cada solicitud a una copia de la consulta enviada y
mostrar sus resultados bajo esa misma consulta. No SHALL presentar resultados
previos como si fueran de una búsqueda pendiente ni aplicar respuestas a una
pantalla descartada o a una solicitud posterior.

#### Scenario: Edición durante una búsqueda
- **WHEN** se inicia una búsqueda y el usuario intenta editar el campo antes de recibir la respuesta
- **THEN** la edición queda deshabilitada durante la espera y la etiqueta y los resultados conservan la consulta enviada

#### Scenario: Nueva consulta después de un resultado
- **WHEN** el usuario termina una búsqueda y envía otra consulta válida
- **THEN** la pantalla pasa a espera sin mostrar los fragmentos anteriores como respuesta de la nueva consulta

#### Scenario: Salida de la pantalla
- **WHEN** una búsqueda termina después de descartarse la pantalla que la inició
- **THEN** su respuesta no modifica una pantalla nueva ni causa una actualización de estado sobre una pantalla descartada

### Requirement: Recuperación con consulta documental conservada
Ante indisponibilidad o timeout, el cliente SHALL conservar la consulta enviada,
mostrar un error recuperable y permitir reintentar esa consulta cuando no haya
otra solicitud pendiente. SHALL mantener citas y fuentes del contrato existente
sin introducir resultados sintéticos ni afirmar generación de respuestas.

#### Scenario: API o modelo temporalmente no disponible
- **WHEN** falla la búsqueda por conexión o devuelve 503 durante preparación/fallo documental
- **THEN** conserva el texto y ofrece reintento sin comunicar éxito ni perder la consulta

#### Scenario: Reintento tras recuperar disponibilidad
- **WHEN** el servicio vuelve a estar disponible y el usuario pulsa Reintentar
- **THEN** se ejecuta una sola búsqueda de la última consulta enviada, incluso si había un borrador distinto antes del reintento

#### Scenario: Respuesta posterior vacía o citable
- **WHEN** el reintento obtiene éxito vacío o fragmentos reales
- **THEN** muestra el estado vacío o las citas correspondientes a la consulta reintentada y conserva la posibilidad de introducir otra consulta
