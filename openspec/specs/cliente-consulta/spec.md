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
