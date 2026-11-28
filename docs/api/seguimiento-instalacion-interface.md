# Contrato de instalaciones y seguimientos

Propuesta de Juanjo para la tarea 3.1 del
[piloto en la nube](../../openspec/changes/piloto-nube-documentos-escaneados/design.md).
Coordina el transporte de la credencial con Williams (tarea 3.3). Las rutas
están en el [OpenAPI de la API](openapi.yaml). Los avisos y su lectura quedan
para la tarea 3.2.

## Credencial de instalación

`POST /api/v1/instalaciones` crea una instalación y emite una credencial opaca
aleatoria de 43 caracteres URL-safe. El servidor guarda solo su SHA-256, así
que la base no contiene ningún valor reutilizable. La respuesta lleva
`Cache-Control: no-store`. La credencial no se registra en logs ni viaja en URLs.

| Cliente | Solicitud | Cómo se conserva y se envía |
| --- | --- | --- |
| Android | `{"transporte": "cabecera"}` | El cuerpo trae `credencial` una sola vez. Flutter la guarda en almacenamiento seguro y la envía en `Authorization: Bearer <credencial>`. |
| Web | `{"transporte": "cookie"}` | El cuerpo no trae la credencial. Llega como cookie `willakuy_instalacion` con `HttpOnly`, `Secure`, `SameSite=Strict` y `Path=/api/v1`. |

Si llegan las dos, la cabecera tiene prioridad. Una credencial ausente, mal
formada o desconocida devuelve 401 `CREDENCIAL_INVALIDA` con
`WWW-Authenticate: Bearer`. El formato se valida antes de consultar la base.
Si se pierde la credencial, la app registra una instalación nueva. Sus
seguimientos anteriores no se recuperan, porque no hay cuenta ni sincronización.

**Para coordinar con Williams.** `SameSite=Strict` exige que Flutter Web y la
API compartan sitio. En Render, eso implica servir la API bajo el mismo dominio
de la web, por ejemplo con una reescritura `/api/*` del Static Site. CORS no
habilita `allow_credentials`, así que una web en otro origen no envía la cookie.
Si se descarta el proxy, hay que decidirlo juntos antes de la 3.3.

## Seguimientos

| Operación | Solicitud | Respuesta |
| --- | --- | --- |
| Listar los propios | `GET /api/v1/seguimientos` | 200 `{items: [Seguimiento]}`, del más reciente al más antiguo. |
| Seguir | `PUT /api/v1/seguimientos/{alcance}/{publicacion_id}` | 201 si se creó y 200 si ya existía, con el mismo cuerpo. |
| Dejar de seguir | `DELETE /api/v1/seguimientos/{alcance}/{publicacion_id}` | 204, aunque el seguimiento no existiera. |

- `alcance` vale `documento` (nuevas versiones de esa ficha) o `convocatoria`
  (publicaciones relacionadas que se incorporen a ella). Una instalación puede
  tener los dos sobre la misma ficha. La tarea 3.2 deduplica el aviso cuando
  ambos coinciden en un mismo evento.
- `Seguimiento` incluye `alcance`, `creado_en` y el resumen de la ficha vigente
  (`ResumenPublicacion` del catálogo), así "Mis seguimientos" no necesita otra
  consulta.
- Solo se pueden seguir fichas visibles del corpus activo (`RAG_CORPUS`). Una
  ficha inexistente o privada devuelve el mismo 404 `NO_ENCONTRADO`. Si una ficha
  deja de ser pública, desaparece del listado. Si se elimina del catálogo, sus
  seguimientos se borran en cascada.
- La identidad del seguimiento es instalación, corpus, publicación y alcance.
  Repetir un alta concurrente no crea otro registro (`ON CONFLICT DO NOTHING`).
  Cada instalación solo lee y modifica sus propios seguimientos.
- CORS admite `PUT`, `DELETE` y la cabecera `Authorization` para los orígenes
  configurados.

## Fuera de alcance

No hay límite de registros por IP ni caducidad de credenciales. Para el piloto
interno se acepta así. Debe revisarse antes de abrir la app al público.
