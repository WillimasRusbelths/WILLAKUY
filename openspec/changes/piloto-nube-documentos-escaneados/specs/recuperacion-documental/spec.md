# Recuperación documental en la nube

## ADDED Requirements

### Requirement: Ingesta de escaneos por versión en la nube

El perfil de nube SHALL permitir que un operador incorpore un PDF autorizado a partir del OCR por página. SHALL registrar identidad, hash, título, fuente, número de página y estado de revisión. SHALL mantener idempotencia por versión y publicar solo evidencia revisada para el uso previsto.

#### Scenario: PDF escaneado sin capa de texto

- **WHEN** el operador incorpora y valida un PDF escaneado autorizado
- **THEN** la búsqueda devuelve pasajes con la página del PDF original y el enlace registrado.

#### Scenario: Archivo idéntico y OCR no disponible

- **WHEN** se repite una ingesta ya procesada o falla el OCR de una versión nueva
- **THEN** una versión procesada se reutiliza y la versión que falla queda pendiente. La versión activa anterior sigue disponible.

#### Scenario: Fechas o tablas dudosas

- **WHEN** el OCR de un dato crítico queda pendiente de revisión
- **THEN** los pasajes cuestionados quedan fuera de la evidencia utilizable hasta que el operador los confirme contra el original.

### Requirement: Búsqueda textual para el perfil de nube

El perfil de nube SHALL recuperar fragmentos por texto y referencias documentales sin requerir modelos locales. SHALL limitar la consulta al corpus publicado y a sus versiones activas, y conservar el contrato de procedencia.

#### Scenario: Número y texto coinciden con un documento

- **WHEN** se consulta el número registrado de una resolución o un término presente en una página activa
- **THEN** el sistema devuelve la evidencia correspondiente con título, identidad, versión, página y URL del documento original.

### Requirement: Respuesta en la nube con evidencia verificable

El servicio SHALL generar la respuesta solo a partir de evidencia elegible y validar las referencias antes de mostrar afirmaciones. SHALL abstenerse ante falta de evidencia y conservar las fuentes recuperadas en fallos de generación.

#### Scenario: Evidencia disponible y cuota de generación agotada

- **WHEN** se recuperan pasajes pero el proveedor agota su cuota
- **THEN** el servicio mantiene el error recuperable del contrato y devuelve los pasajes citables disponibles.

#### Scenario: Consulta fuera del corpus

- **WHEN** la consulta carece de evidencia suficiente
- **THEN** el sistema se abstiene sin inventar una respuesta ni una fuente.

### Requirement: Catálogo y relación entre publicaciones

El sistema SHALL listar publicaciones verificadas por texto, tipo, año y UGEL cuando haya metadatos. SHALL mostrar una ficha con fuente oficial y agrupar los documentos asociados a una convocatoria mediante relaciones confirmadas.

#### Scenario: Corrección publicada como documento nuevo

- **WHEN** el operador vincula y publica una fe de erratas para una convocatoria
- **THEN** la ficha muestra el vínculo y permite abrir la fuente de la corrección.
