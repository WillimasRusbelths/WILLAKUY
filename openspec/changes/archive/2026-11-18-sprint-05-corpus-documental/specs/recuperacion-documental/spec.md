## ADDED Requirements

### Requirement: Procedencia de varios documentos
La preparación de un corpus SHALL registrar el ID, título, hash y fuente de
cada documento y SHALL distinguir muestras sintéticas de institucionales.
Un archivo institucional SHALL contar con autorización verificable antes de su ingesta.

#### Scenario: Dos documentos de prueba
- **WHEN** se ingieren dos PDF válidos de distintos ID en el mismo corpus
- **THEN** la recuperación permite verificar el ID, hash, página y fuente de los fragmentos de cada documento

#### Scenario: Muestra institucional pendiente
- **WHEN** falta la autorización de un PDF institucional
- **THEN** el operador lo deja pendiente y puede ejecutar la aceptación con muestras sintéticas

### Requirement: Aceptación de versiones y aislamiento de corpus
La evaluación SHALL comprobar que el corpus configurado y las versiones
activas determinan qué fragmentos pueden recuperarse. SHALL registrar las
identidades, versiones y páginas esperadas con evidencia reproducible.

#### Scenario: Publicación de otra versión del mismo documento
- **WHEN** se ingieren sucesivamente dos contenidos del mismo ID
- **THEN** la búsqueda devuelve fragmentos de la versión activa y excluye los de la versión anterior

#### Scenario: Documento en un corpus distinto
- **WHEN** un PDF solo se ingiere en un segundo corpus
- **THEN** no aparece entre los fragmentos de la consulta al primer corpus
