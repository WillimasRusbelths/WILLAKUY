# Contrato propuesto de administración documental

Estado: borrador de planificación ADM-01, no endpoints implementados. Juanjo y sus
consumidores deben contrastarlo antes de extender el OpenAPI compartido. Los nombres
son propuesta para construir y probar, no garantía de compatibilidad ya desplegada.
No modifica el contrato público del piloto en esta entrega.

El [OpenAPI propuesto](administracion-documental.openapi.yaml) define campos, entradas,
respuestas y autenticación de cada operación. El catálogo y las citas siguen
usando sus contratos vigentes.

## Convenciones

Prefijo /api/v1/admin. Mismo origen del portal mediante proxy /api; cookie
administrativa distinta de la cookie de instalación, path /api/v1/admin.
Respuestas sensibles con Cache-Control: no-store. IDs documentales/publicaciones
y hashes conservan contratos existentes. Paginación administrativa pagina/tamano
fijo 20/items/total. Buscar solo dentro del corpus autorizado por servidor; el
cliente no selecciona arbitrariamente otro corpus.

Errores con código seguro e id_solicitud, sin token, email ajeno, extractos ni claves:
401 sesión ausente/vencida, 403 cuenta sin permiso u origen/CSRF inválido,
404 recurso inexistente/no accesible, 409 conflicto/versión de edición obsoleta,
413 bytes excedidos, 422 entrada inválida, 429 límite de concurrencia,
503 proveedor/storage no disponible, 504 plazo agotado con resultado incierto.
No reutilizar los códigos HTTP del generador público para describir éxito de OCR.
Control optimista de edición mediante revision/If-Match y 409 para evitar sobreescrituras.
El encabezado `If-Match` contiene la revisión decimal entre comillas. La edición
de página usa su revisión. Los cambios de página también incrementan la revisión del
documento. Las demás mutaciones documentales condicionadas usan la revisión del
documento. En una repetición idéntica de una publicación confirmada, se devuelve
el resultado previo sin volver a ejecutar la operación.

## Sesión y permisos

| Método/ruta propuestos | Operación |
| --- | --- |
| GET /sesion/desafio | Emitir desafío/nonce temporal de un solo uso con protección CSRF; no concede permisos. |
| POST /sesion/google | Recibir credential y desafío; validar Google y permiso local, crear cookie. |
| GET /sesion | Identidad mínima del administrador activo, expiración y necesidad de reautenticación. |
| POST /sesion/cerrar | Invalidar sesión y eliminar cookie con el mismo path. |
| POST /sesion/reauth | Verificación Google reciente para cambios de acceso. |
| GET /administradores | Listar activos y autorizaciones pendientes, solo admin. |
| POST /administradores/autorizaciones | Autorizar correo Google verificable pendiente de vinculación; no enviar correo. |
| DELETE /administradores/autorizaciones/{id} | Cancelar autorización todavía no consumida. |
| POST /administradores/{id}/revocacion | Revocar con motivo, confirmación, reautenticación y protección del último activo. |

El comando bootstrap no es endpoint público. Una autorización pending no equivale
a cuenta verificada. Persistir sub tras el primer login admitido por la política
Gmail/Workspace; email_verified aislado para correo externo no basta.

El navegador obtiene `nonce`, `desafio_id` y `csrf_token` en el desafío. Envía
el nonce al SDK de Google y, al backend, la credencial con `desafio_id` y
`X-CSRF-Token`. El servidor liga el desafío a su cookie y lo consume una sola
vez. Terminada la autenticación, el token CSRF de la sesión protege sus mutaciones.
La reautenticación emite un desafío nuevo y también exige la cookie de sesión.
El desafío rechaza solicitudes iniciadas por un navegador fuera del mismo origen.
El inicio de sesión y la reautenticación devuelven `429 limite_temporal` si la
instancia alcanza su límite de verificaciones simultáneas.
Autorizar, cancelar y revocar acceso requieren confirmación, origen permitido,
CSRF y una comprobación Google de los últimos cinco minutos. La sesión vence
al cumplir ocho horas desde su emisión o treinta minutos de inactividad.

## Documentos, intentos y auditoría

| Método/ruta propuestos | Operación |
| --- | --- |
| GET /documentos | Borradores y publicados con q/estado/pagina, sin exponerlos al portal. |
| POST /documentos | Carga multipart: archivo y metadatos; 201 nuevo, 200 duplicado compatible, 409 conflicto. |
| GET /documentos/{id} | Detalle administrativo, fechas, revisiones y estado del intento. |
| PATCH /documentos/{id} | Modificar metadatos con revisión esperada; no sobrescribir evidencia publicada. |
| POST /documentos/{id}/versiones | Incorporar nuevo PDF conservando ID documental e historial. |
| GET /documentos/{id}/versiones/{hash}/pdf | Leer original privado, con sesión administrativa. |
| POST /documentos/{id}/versiones/{hash}/intentos | Crear/reintentar explícitamente una extracción; no duplicar intento en curso. |
| GET /intentos/{id} | Consultar fase, código de fallo, comienzo/fin y posibilidad de reintento, sin porcentaje inventado. |
| GET /documentos/{id}/versiones/{hash}/paginas | Texto OCR, revisión derivada y aprobaciones por página. |
| PATCH /documentos/{id}/versiones/{hash}/paginas/{pagina} | Guardar revisión de texto con revision esperada y auditoría. |
| POST /documentos/{id}/versiones/{hash}/publicacion | Confirmar páginas, metadatos y relaciones en unidad transaccional; idempotente. |
| POST /documentos/{id}/retiro | Retirar con motivo y bloquear nuevas exposiciones públicas internas. |
| GET /historial | Historial paginado por acción/recurso/actor/fecha; solo admin. |

El POST de intento puede responder 202 con ID; eso solo significa intento registrado,
no trabajo terminado ni worker durable. ADM-07/16 acuerdan su ejecución acotada y
recuperación: no afirmar continuación garantizada sin navegador o proceso.
El documento permanece recuperable aunque la petición del navegador se interrumpa.
Si el resultado del envío es incierto, `504` incluye `intento_id` para consultar
su estado. Reenviarlo solo es posible tras confirmación explícita.

Campos administrativos a concretar: id, publicacion_id, documento_id, version,
titulo, tipo, ugel, fecha_documento (date verificable), fuente_oficial_url opcional,
archivo/tamano_bytes/paginas, estado_documento, estado_ocr, revision, cargado_en,
publicado_en, paginas_aprobadas/excluidas y relaciones. Separar DTO de presentación
del enum OCR en DB. El alias actual fecha_publicacion del catálogo conserva su
semántica acordada; no cambiarlo desde el frontend.

## Fechas, compatibilidad y transacción

- `fecha_documento` es la fecha oficial verificable del PDF, en formato
  `YYYY-MM-DD`. Puede faltar durante la edición. Publicar sin ella devuelve
  `422 fecha_documento_requerida`. Al publicar alimenta el campo público
  `fecha_publicacion` de la ficha para preservar orden y filtros del catálogo.
- `cargado_en` registra la carga y `publicado_en` el momento en que se hace
  pública la versión. Se exponen como instantes UTC con sufijo `Z` y se muestran
  en America/Lima. La fecha del PDF se muestra como fecha civil, sin conversión horaria.
- `documento_id` identifica el documento; `publicacion_id`, su ficha de catálogo.
  `version` es el SHA-256 del PDF. Se conservan los IDs y las fuentes históricas.
  Las relaciones reutilizan IDs de publicación del mismo corpus.
- Una conexión y una transacción PostgreSQL controladas por el servicio ejecutan
  el bloqueo del documento y la verificación de revisión, registran la revisión
  publicada, actualizan ficha pública y relaciones, activan la versión y registran
  la auditoría. La ficha es visible antes de activar la versión dentro de la transacción.
  El trigger de `0006` registra los avisos en esa misma transacción. El commit se
  hace una sola vez. Un fallo revierte activación, visibilidad, relaciones, auditoría
  y avisos. El servicio deberá reutilizar las operaciones SQL existentes con una
  transacción del llamador y sin commits internos.
- Las páginas aprobadas y excluidas deben ser disjuntas y cubrir todas las páginas
  de la versión extraída. Cada página aprobada requiere texto utilizable y una
  revisión confirmada. Al retirar se deshabilitan conjuntamente ficha, recuperación
  y descarga pública y se conserva el original privado y su historial.

## Descarga pública y procedencia

La ruta propuesta `GET /api/v1/documentos/{id}/versiones/{hash}/pdf` identifica
originales que fueron publicados y siguen autorizados. No crear una descarga pública por solo
conocer la clave del objeto. Validar documento público y versión históricamente
publicada; un retirado o borrador devuelve la misma respuesta no disponible.
Mantener fuente_oficial_url separada de URL interna de copia. Las fuentes existentes
mantienen su URL histórica; no reescribir todas las citas al introducir este módulo.

No aceptar URL arbitraria para descargar en servidor: la entrada inicial es un
archivo seleccionado y un enlace de procedencia validado como metadato.
Las claves de almacenamiento y de Mistral permanecen en servidor.

## Casos de contrato mínimos

Token falso/audience ajena/nonce repetido, cuenta Google no autorizada, instalación
anónima ante ruta admin, origen/CSRF incorrecto, revocación efectiva, último admin
concurrente, PDF vacío/cifrado/superior a límites, original privado por hash conocido,
duplicado y metadatos conflictivos, intento incierto, edición obsoleta, publicación
doble, rollback de aviso, retiro en buscar/responder/descarga y cita histórica exacta.
Ejemplos exclusivamente sintéticos y dobles exclusivamente en pruebas/desarrollo.
