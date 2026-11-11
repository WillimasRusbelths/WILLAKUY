## ADDED Requirements

### Requirement: Interpretación acotada de consultas de plazas
El asistente SHALL aceptar una consulta de texto de 1 a 500 caracteres después
de recortar espacios externos y SHALL reconocer solo la gramática versionada
para catálogo UGEL, listado de plazas vigentes y detalle por ID público. SHALL
preservar los valores literales usados como filtros.

#### Scenario: Consulta válida de plazas por UGEL
- **WHEN** una consulta coincide con el patrón de listado por UGEL y el servicio está habilitado
- **THEN** el asistente llama una vez a la herramienta de listado con la UGEL literal y devuelve los datos SQL

#### Scenario: Consulta fuera del alcance
- **WHEN** el texto válido es ambiguo, documental, mixto o ajeno a la gramática
- **THEN** la ruta devuelve `no_soportada` sin invocar la herramienta SQL

#### Scenario: Entrada HTTP inválida
- **WHEN** falta la consulta, se excede su límite o el cuerpo incluye campos adicionales
- **THEN** la ruta devuelve HTTP 422 sin invocar la herramienta SQL

### Requirement: Resultados trazables y errores del asistente
El servicio SHALL reutilizar la herramienta SQL interna para las operaciones
admitidas y SHALL devolver su resultado público con origen SQL y fuentes cuando
correspondan. SHALL distinguir resultados vacíos, IDs no encontrados y errores
operativos. La habilitación SHALL depender de la configuración del operador.

#### Scenario: Listado vacío sin ampliar el filtro
- **WHEN** la UGEL solicitada no tiene plazas vigentes
- **THEN** la respuesta indica origen SQL y total cero sin quitar el filtro ni inventar plazas

#### Scenario: Detalle privado o inexistente
- **WHEN** el asistente consulta un ID privado o inexistente
- **THEN** la respuesta es HTTP 404 con la misma estructura y mensaje en ambos casos

#### Scenario: Función deshabilitada o SQL no disponible
- **WHEN** la consulta admitida se realiza con la herramienta deshabilitada o con la DB caída
- **THEN** devuelve HTTP 503 con un error seguro y sin datos de plazas

#### Scenario: Tiempo de SQL agotado
- **WHEN** una operación admitida supera el límite de consulta SQL
- **THEN** devuelve HTTP 504 sin datos parciales y permite una consulta posterior
