## ADDED Requirements

### Requirement: Ensayo interno de despliegue reproducible

El equipo SHALL poder preparar desde un clon limpio un entorno de ensayo
aislado de Docker Compose con PostgreSQL/pgvector, FastAPI, Flutter web y
un manifiesto E5 verificado. SHALL registrar el commit, las versiones y la
configuración pública necesaria para reproducir el ensayo.

#### Scenario: Arranque aislado con datos sintéticos

- **WHEN** se prepara el perfil interno, se aplican las migraciones y se cargan las fixtures
- **THEN** el navegador accede al origen local de Flutter y la API expone salud SQL y disponibilidad documental comprobables

#### Scenario: Origen web configurado

- **WHEN** se solicitan las rutas del ensayo desde el origen web configurado y desde un origen ajeno
- **THEN** la API autoriza mediante CORS el origen configurado y omite esa autorización para el origen ajeno

### Requirement: Aceptación del piloto interno con servicios reales

El ensayo SHALL verificar la plaza pública y la evidencia documental
esperadas con PostgreSQL, API, E5 y Flutter reales y SHALL registrar
resultados por caso y capturas reproducibles.

#### Scenario: Plaza y procedencia documental verificadas

- **WHEN** Flutter consulta la plaza y el documento del ensayo
- **THEN** abre sus URLs de origen esperadas y el contraste documental conserva versión y página, excluida la evidencia de versiones anteriores y del corpus ajeno

#### Scenario: E5 indisponible y recuperación

- **WHEN** se inicia la API de ensayo con un manifiesto documental inválido y luego se reinicia con el manifiesto válido
- **THEN** durante el fallo se conserva la consulta de plazas y se informa indisponibilidad documental, y después se recupera la búsqueda con la procedencia esperada
