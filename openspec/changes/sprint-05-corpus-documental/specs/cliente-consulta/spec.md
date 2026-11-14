## ADDED Requirements

### Requirement: Identificación de fragmentos de distintos documentos
El cliente SHALL mostrar título, página, identidad y versión del documento,
junto al enlace de origen devuelto para cada fragmento.

#### Scenario: Resultados procedentes de dos PDF
- **WHEN** se reciben fragmentos de documentos distintos, incluso si comparten el título
- **THEN** la persona puede distinguirlos y abrir el enlace correspondiente a cada fragmento

#### Scenario: Consulta posterior sin resultados
- **WHEN** una consulta posterior devuelve una lista vacía
- **THEN** la interfaz muestra el estado vacío sin presentar fuentes de la consulta anterior como resultados nuevos
