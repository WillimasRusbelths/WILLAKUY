# Operación del piloto gratuito en la nube

## ADDED Requirements

### Requirement: Piloto reproducible sin modelos locales

El equipo SHALL poder publicar desde una revisión del repositorio la web y la API conectadas a PostgreSQL y a los proveedores gratuitos configurados. El perfil SHALL arrancar sin modelos locales y conservar las credenciales en servicios de servidor.

#### Scenario: Despliegue nuevo desde una revisión aprobada

- **WHEN** el operador provisiona la base, aplica las migraciones y publica web y API
- **THEN** la URL HTTPS carga el cliente, consulta la API y devuelve la salud de SQL y el estado documental pertinente.

### Requirement: Operación dentro de cuotas y restauración de demo

El perfil SHALL operar con planes gratuitos y documentar el procedimiento para restaurar la demo. Ante falta de cuota o acceso SHALL registrar el bloqueo y mantener los recorridos independientes disponibles.

#### Scenario: Cuota gratuita de OCR agotada

- **WHEN** el servicio de OCR agota la cuota gratuita
- **THEN** la ingesta queda pendiente y los documentos publicados siguen consultables.

#### Scenario: Reemplazo de la base de demostración

- **WHEN** el operador prepara una base de sustitución para la demo
- **THEN** el equipo puede restaurar y verificar el corpus de prueba, las plazas, los seguimientos y los avisos.
