# Operación y recuperación de documentos administrativos

## ADDED Requirements

### Requirement: Almacenamiento persistente independiente del contenedor

Los originales SHALL guardarse como objetos privados inmutables en un proveedor
autorizado, con claves solo del servidor y URL pública estable por versión cuando
corresponda. El sistema MUST NOT depender del disco efímero de Render ni guardar
URLs firmadas que vencen como fuente permanente.

#### Scenario: Reinicio o despliegue

- **WHEN** se reemplaza el contenedor de la API
- **THEN** los originales continúan recuperables con el mismo hash y permisos.

#### Scenario: Restauración

- **WHEN** se restaura una copia coherente de PostgreSQL y objetos en un entorno aislado
- **THEN** documentos, originales y revisiones coinciden por hash y los privados siguen privados.

### Requirement: Límites y contratos reutilizados

La primera entrega SHALL aceptar solo PDF válido sin contraseña, de 1 a 20 páginas
y hasta 10485760 bytes. SHALL validar antes de llamar al proveedor y reutilizar el
adaptador Mistral existente con modelo fijado y respuesta acotada.

#### Scenario: Archivo demasiado grande

- **WHEN** un archivo supera 10485760 bytes
- **THEN** se devuelve 413 sin llamar a OCR ni publicar el documento.

#### Scenario: PDF inválido, cifrado o con demasiadas páginas

- **WHEN** el archivo no es un PDF válido sin contraseña o supera 20 páginas
- **THEN** se devuelve 422 antes de llamar al proveedor.

### Requirement: Intentos persistentes sin reenvío incierto

El sistema SHALL registrar intentos OCR y limitar a uno activo en el piloto,
coordinado en PostgreSQL. SHALL diferenciar cuota, timeout, indisponibilidad y
respuesta inválida; conservar la versión activa y permitir reintento explícito.
MUST NOT prometer ejecución autónoma por cerrar el navegador ni reintentar
automáticamente una solicitud cuyo resultado es incierto.

#### Scenario: Hash incorporado de nuevo

- **WHEN** se presenta el mismo documento y hash ya extraído con metadatos compatibles
- **THEN** se reutiliza su resultado sin nueva llamada a Mistral.

#### Scenario: Timeout o reinicio

- **WHEN** se pierde el proceso o vence la espera sin resultado confirmado
- **THEN** el intento no queda bloqueado para siempre, se informa resultado incierto y se exige decisión explícita antes de reenviarlo.

#### Scenario: Proveedor no habilitado

- **WHEN** no existe acceso autorizado a OCR real
- **THEN** se registra el bloqueo y no se usan respuestas sintéticas como extracción de producción ni se declara aceptado el recorrido real.
