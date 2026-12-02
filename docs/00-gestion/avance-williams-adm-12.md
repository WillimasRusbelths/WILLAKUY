# Williams · ADM-12 · Documentos y nueva publicación

Base del cliente: PR #86, `ed13f9a7d30b68271c1472090089efb852f32c99`.
Contrato: PR #83, `0b17d60f01bf6ae6344d3386d1a37b0392a9ca28`,
`docs/api/administracion-documental.openapi.yaml`.

## Comportamiento

- Panel privado tras la sesión ADM-11, con listado administrativo, búsqueda y
  filtro de estado combinados, páginas de 20, tabla en escritorio y tarjetas en móvil.
- Nueva publicación selecciona un PDF y carga metadatos mediante multipart al
  mismo origen `/api/v1/admin/documentos`, con cookie administrativa y CSRF.
- Título/tipo obligatorios; UGEL, fecha oficial y enlace de procedencia opcionales.
  La fecha civil no se convierte ni se inventa. Carga y publicación se muestran
  por separado en Lima (UTC-5). El navegador no descarga el enlace oficial.
- Prevalidación local de tamaño (10 MiB), extensión y firma PDF. El servidor ADM-06
  debe validar estructura, contraseña y 1–20 páginas antes del OCR; el cliente no
  afirma verificar estos últimos por inspección de cadenas.
- Un solo envío concurrente; 201 confirma nuevo borrador y 200 documento reutilizado.
  No se invoca OCR ni publicación. Un resultado incierto bloquea nuevos envíos
  hasta revisar el listado y confirmar explícitamente el reintento.
- El formulario y el PDF sobreviven al cambio listado/formulario y a errores
  recuperables. No se guardan en localStorage. Vencimiento/revocación eliminan
  el panel y su estado privado; no se transfieren borradores entre cuentas.
- Estados de carga, vacío, error, conflicto, límites y servicio no implementado.
  La paginación rechaza respuestas incompatibles y descarta resultados tardíos.

## Verificación y dependencias

Se añaden pruebas de transporte, concurrencia, navegación, validación, errores,
revocación y diseño a 320/390 px con escala 1.6. Los dobles y datos sintéticos viven
solo en `tecnologia/app/test/`. Ninguno se usa como backend de producción.

Análisis Dart 3.9.2 local sin incidencias. La ejecución de Flutter y las pruebas
se verifican en GitHub Actions con Flutter 3.35.7. El runtime local conserva el
SDK pero carece de parte de las dependencias del propio ejecutor Flutter.

ADM-06 y el adaptador de almacenamiento ADM-05 siguen pendientes en el repositorio
al comenzar esta entrega. Por tanto, no se acredita carga HTTP con backend/DB y
objetos reales, privacidad efectiva del servidor ni aceptación pública. La
interfaz consume el contrato existente; no sustituye las tareas de Juanjo o Jhonathan.

ADM-13 incorporará revisión PDF/texto y publicación/retiro. ADM-14 incorporará
Administradores e Historial. La tarea ADM-12 queda entregada por separado para
revisión técnica; la aceptación completa requiere ADM-06, almacenamiento y el
recorrido integrado. Elio mantiene el checklist compartido. No se modifica main.
