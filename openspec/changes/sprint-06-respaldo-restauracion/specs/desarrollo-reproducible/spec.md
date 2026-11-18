## ADDED Requirements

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
