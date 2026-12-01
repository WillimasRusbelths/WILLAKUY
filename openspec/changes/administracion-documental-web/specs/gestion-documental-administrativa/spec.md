# Gestión administrativa y publicación documental

## ADDED Requirements

### Requirement: Borradores privados con original verificable

El sistema SHALL conservar los bytes originales inmutables y su hash antes de
permitir publicación. SHALL guardar metadatos y fechas trazables sin confundir
fecha documental, carga y publicación. Borradores MUST NOT aparecer en catálogo,
búsqueda, respuesta, avisos ni descargas públicas.

#### Scenario: Acceso por identificador conocido

- **WHEN** una persona sin sesión administrativa conoce el ID, hash o ruta de un borrador
- **THEN** no puede descargarlo ni recuperarlo en consulta pública.

#### Scenario: Fecha oficial desconocida

- **WHEN** el encargado no puede verificar la fecha documental requerida por el contrato público actual
- **THEN** puede guardar el borrador pero no publicarlo asignando artificialmente la fecha de carga.

### Requirement: Revisión separada del documento original

El sistema SHALL conservar salida OCR original y revisiones derivadas auditadas.
SHALL excluir páginas no revisadas, impedir aprobación de páginas vacías y mostrar
explícitamente cualquier aprobación parcial. Corregir texto MUST NOT alterar el PDF
ni cambiar silenciosamente una instantánea de evidencia ya publicada.

#### Scenario: Corrección de texto

- **WHEN** el encargado guarda una corrección sobre el texto extraído
- **THEN** se conserva actor, fecha y revisión previa, el PDF mantiene su hash y la revisión pendiente no modifica la evidencia pública.

#### Scenario: Página incompleta

- **WHEN** una extracción está incompleta o una página no está aprobada
- **THEN** esa página no se utiliza como evidencia y no se afirma que se revisó el documento íntegro.

### Requirement: Publicación y retiro coherentes

El sistema SHALL confirmar revisión, activación, visibilidad y auditoría mediante
una unidad transaccional compatible con los triggers existentes. SHALL conservar
citas históricas por documento/versión, no duplicar avisos y retirar contenido de
todas las nuevas consultas públicas cuando se retira una publicación.

#### Scenario: Publicación repetida o fallida

- **WHEN** se confirma dos veces la misma versión o falla la transacción
- **THEN** la primera situación produce como máximo un aviso por evento e instalación y la segunda no deja publicación ni aviso parcial.

#### Scenario: Retirar una ficha con texto activo

- **WHEN** un administrador retira una publicación
- **THEN** deja de aparecer en catálogo, buscar y responder; la copia interna no puede descargarse anónimamente y la auditoría conserva el motivo.

#### Scenario: Nueva versión y fuente histórica

- **WHEN** se publica una nueva versión de un documento que sigue público
- **THEN** la ficha muestra la actual y la cita anterior mantiene el enlace a los bytes originales de su hash, nunca a un borrador.

#### Scenario: PDF de plazas

- **WHEN** se publica un cuadro de plazas como documento
- **THEN** la operación no crea ni modifica plazas SQL automáticamente.
