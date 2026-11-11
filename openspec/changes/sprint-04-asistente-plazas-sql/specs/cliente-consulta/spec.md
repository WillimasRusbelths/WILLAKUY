## ADDED Requirements

### Requirement: Asistente de plazas en Flutter
Flutter SHALL ofrecer una entrada de consulta al asistente de plazas y SHALL
mostrar datos devueltos por SQL con sus fuentes cuando correspondan. SHALL
distinguir resultados vacíos, preguntas fuera del alcance y fallos, y conservar
el texto para reintentar un fallo recuperable.

#### Scenario: Consulta respondida con fuente
- **WHEN** el asistente devuelve una plaza pública
- **THEN** la pantalla muestra los datos recibidos y ofrece el enlace de fuente devuelto por la API

#### Scenario: Resultado vacío o pregunta fuera del alcance
- **WHEN** el asistente devuelve total cero o `no_soportada`
- **THEN** Flutter muestra el estado correspondiente sin presentar datos anteriores como resultados de esa consulta

#### Scenario: Recuperación después de indisponibilidad
- **WHEN** el asistente devuelve un fallo recuperable y la persona reintenta
- **THEN** Flutter conserva la consulta, realiza un único nuevo envío y muestra el resultado de ese intento
