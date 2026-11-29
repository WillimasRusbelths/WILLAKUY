# Contrato de instalaciones y seguimientos

Propuesta de Juanjo para la tarea 3.1 del
[piloto en la nube](../../openspec/changes/piloto-nube-documentos-escaneados/design.md).
Coordina el transporte de la credencial con Williams (tarea 3.3). Las rutas
están en el [OpenAPI de la API](openapi.yaml). La sección de avisos corresponde
a la tarea 3.2.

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

## Avisos al publicar (tarea 3.2)

Los eventos se registran con triggers de PostgreSQL (migración
`0006_avisos_publicacion`), en la misma transacción que publica o vincula. Si la
publicación falla, no queda ningún aviso. Ninguna ruta de publicación tiene que
acordarse de avisar.

| Hecho publicado | Clave del evento | Quién recibe el aviso |
| --- | --- | --- |
| Se activa una versión verificada de una ficha visible (`RecuperadorSql.publicar`) | `version:<ficha>:<hash>` | Quien sigue esa ficha con cualquier alcance, y quien sigue como `convocatoria` una ficha relacionada. |
| Se vinculan dos fichas visibles (`catalogo_publicaciones.vincular`), o una ficha vinculada pasa a pública (`registrar_publicacion`) | `relacion:<origen>:<destino>` en cada sentido | Quien sigue el origen como `convocatoria`. El aviso apunta a la otra ficha. |

- La clave es única por corpus. Reintentar la misma publicación o vinculación,
  o reactivar una versión anterior, no crea otro evento.
- Cada instalación recibe a lo sumo un aviso por evento (`evento_id`,
  `instalacion_id`), aunque coincidan sus seguimientos de documento y convocatoria.
- Los destinatarios se calculan al publicar. Una baja anterior impide los avisos
  futuros y conserva el historial ya registrado.
- Una ficha todavía privada no genera eventos. Si se vincula mientras es
  privada, el aviso de esa relación se registra cuando pasa a pública. Retirarla
  y volver a publicarla no repite el aviso.

| Operación | Solicitud | Respuesta |
| --- | --- | --- |
| Historial y pendientes | `GET /api/v1/avisos?pagina=1` | 200 con `items`, `pagina`, `tamano` (20), `total` y `pendientes`, del más reciente al más antiguo. |
| Marcar como leído | `PUT /api/v1/avisos/{aviso_id}/lectura` | 200 con el aviso. Repetirlo conserva la fecha de la primera lectura. |

- Cada `Aviso` trae `motivo` (`nueva_version` o `publicacion_relacionada`),
  `version` publicada en el evento, `relacionada_con` y el resumen vigente de
  la ficha. La campana abre `/api/v1/publicaciones/{publicacion.id}`, que muestra
  la versión actual.
- Solo se listan avisos cuya ficha sigue visible. Un aviso ajeno, inexistente o
  de una ficha retirada devuelve el mismo 404.

## Fuera de alcance

No hay límite de registros por IP ni caducidad de credenciales. Para el piloto
interno se acepta así. Debe revisarse antes de abrir la app al público. Tampoco
hay push, correo ni Firebase: los avisos se leen dentro de la app, según el diseño.
