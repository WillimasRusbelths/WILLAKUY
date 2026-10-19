# consulta-plazas Specification

## Purpose

Permitir consultar plazas verificadas del piloto con filtros y detalle, conservando
fuente y vigencia sin inventar información procedente de documentos o del modelo.

## Requirements

### Requirement: Importación mínima verificada
El sistema SHALL importar un cuadro estructurado pequeño validando identidad,
campos obligatorios y fuente, informando filas aceptadas o rechazadas sin crear
duplicados al repetir la misma muestra.

#### Scenario: Muestra válida
- **WHEN** el operador importa una muestra válida con código estable, institución, cargo, fechas, estado y URL de fuente
- **THEN** la plaza queda persistida y el reporte permite verificar la fila aceptada

#### Scenario: Repetición de la muestra
- **WHEN** el operador importa nuevamente una muestra idéntica
- **THEN** no crea otra plaza con la misma identidad y el reporte identifica el registro existente

#### Scenario: Falta fuente
- **WHEN** una fila no contiene una fuente válida según el formato acordado
- **THEN** la rechaza con motivo comprobable y no la publica como plaza verificada

### Requirement: Listado de plazas vigentes
El sistema SHALL listar solo plazas públicas cuyo estado y fecha de cierre permitan
considerarlas vigentes en America/Lima, aplicar los filtros solicitados y devolver
paginación y total. Los valores mostrados SHALL proceder de registros persistidos.

#### Scenario: Filtro de UGEL
- **WHEN** se consulta el listado con una UGEL del catálogo
- **THEN** todas las plazas devueltas corresponden a esa UGEL y el total coincide con las coincidencias

#### Scenario: Plaza vencida
- **WHEN** una plaza supera su fecha de cierre según la regla diaria acordada en America/Lima
- **THEN** no aparece en el listado de plazas vigentes aunque el registro siga almacenado

#### Scenario: Sin coincidencias
- **WHEN** ningún registro vigente satisface el filtro
- **THEN** devuelve una lista vacía y total cero sin inventar plazas ni modificar silenciosamente el filtro

### Requirement: Detalle con fuente y estado
El sistema SHALL devolver el detalle de una plaza pública con identidad, campos
disponibles, estado y URL de fuente; SHALL informar ausencia cuando el ID no exista
o no sea público, y señalar la vigencia del registro cuando se consulte directamente.

#### Scenario: Detalle público
- **WHEN** el cliente solicita un ID público existente
- **THEN** recibe su detalle y el enlace oficial almacenado, mostrando su estado actual

#### Scenario: ID inexistente o no público
- **WHEN** el cliente solicita un ID inexistente o de un registro no público
- **THEN** responde HTTP 404 sin filtrar información privada
