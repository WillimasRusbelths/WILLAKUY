# cliente-consulta Specification

## Purpose

Ofrecer un recorrido web mínimo que permita comprobar plazas y evidencia
documental contra la API real, con mensajes claros cuando faltan resultados o servicios.

## Requirements

### Requirement: Recorrido de plazas conectado
El cliente web SHALL consultar la API para mostrar listado de plazas, aplicar un
filtro y abrir detalle con estado y fuente. SHALL usar registros de la API real
en el recorrido de aceptación, sin incluir respuestas de prueba en producción.

#### Scenario: Lista y detalle
- **WHEN** el usuario abre el listado y selecciona una plaza importada
- **THEN** visualiza el detalle correspondiente al mismo ID y puede abrir su URL de fuente

#### Scenario: Cambio de filtro
- **WHEN** el usuario selecciona una UGEL y solicita resultados
- **THEN** el cliente envía ese filtro al contrato acordado y muestra la respuesta de la API

### Requirement: Búsqueda documental con citas
El cliente web SHALL permitir introducir una consulta documental y mostrar
fragmentos recuperados con título, página y fuente. SHALL presentar los fragmentos
como evidencia recuperada y como texto, sin ejecutarlos ni presentarlos como una respuesta generada.

#### Scenario: Fragmento citable
- **WHEN** la API devuelve un fragmento de la página de referencia del PDF
- **THEN** el cliente muestra su texto, título, página y enlace de fuente y permite verificar su procedencia

### Requirement: Estados de interacción claros
El cliente web SHALL distinguir carga, resultados vacíos y errores de conexión,
informar el estado y permitir reintentar sin sustituir el resultado por datos ficticios.

#### Scenario: API no disponible
- **WHEN** la solicitud falla porque la API está detenida
- **THEN** el cliente muestra error y opción de reintento sin dejar una carga indefinida ni mostrar éxito

#### Scenario: Resultado vacío
- **WHEN** la API devuelve una lista de resultados vacía
- **THEN** el cliente muestra un estado vacío explícito y mantiene el filtro o la consulta introducidos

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

### Requirement: Identificación de fragmentos de distintos documentos
El cliente SHALL mostrar título, página, identidad y versión del documento,
junto al enlace de origen devuelto para cada fragmento.

#### Scenario: Resultados procedentes de dos PDF
- **WHEN** se reciben fragmentos de documentos distintos, incluso si comparten el título
- **THEN** la persona puede distinguirlos y abrir el enlace correspondiente a cada fragmento

#### Scenario: Consulta posterior sin resultados
- **WHEN** una consulta posterior devuelve una lista vacía
- **THEN** la interfaz muestra el estado vacío sin presentar fuentes de la consulta anterior como resultados nuevos
