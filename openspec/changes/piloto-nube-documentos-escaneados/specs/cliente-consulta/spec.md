# Consulta y exploración en web y Android

## ADDED Requirements

### Requirement: Consulta adaptable desde web y Android

El cliente SHALL ofrecer acceso al asistente documental, las plazas verificadas y el catálogo desde pantallas adaptables conectadas a la API desplegada. SHALL mostrar por separado los estados de espera, abstención y fallo recuperable.

#### Scenario: Consultar desde un teléfono

- **WHEN** la persona consulta un documento desde un Android real conectado por datos móviles
- **THEN** puede abrir el original desde la cita, ver el número de página y consultar plazas por UGEL desde el mismo cliente.

#### Scenario: Generación temporalmente indisponible

- **WHEN** el generador falla y la API devuelve evidencia recuperada
- **THEN** Flutter la muestra como fragmentos y ofrece reintentar la consulta.

### Requirement: Fichas y acceso al trámite oficial

El cliente SHALL abrir la ficha correspondiente desde el catálogo y los avisos, mostrar los documentos relacionados y enlazar a SIDWARI para consultar expedientes.

#### Scenario: Consulta de convocatoria y expediente

- **WHEN** la persona abre una convocatoria o el acceso de expediente
- **THEN** ve sus publicaciones relacionadas o abre el enlace oficial de SIDWARI, respectivamente.
