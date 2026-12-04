# Avance de aceptación 3.5 — Elio

Fecha de comprobación: 2026-12-04, America/Lima.
Estado: entrega cerrada administrativamente el 2026-12-04 por solicitud expresa del usuario. Aceptación técnica parcial; pendientes conservados en [#97](https://github.com/WillimasRusbelths/WILLAKUY/issues/97). No acredita revisión conjunta.

## Alcance y procedencia

Entorno público: https://willakuy-web.onrender.com, mediante su proxy `/api/v1`.
Cliente real Flutter en Chromium de escritorio, 1280 × 900, sin sustituir las respuestas del servidor. Se habilitó accesibilidad para automatizar los controles. La validación TLS se mantuvo activa con la CA de este entorno. Solo se usaron la ficha y los PDF sintéticos del ensayo. No se incorporaron documentos institucionales, no se invocó OCR y no se cambiaron las versiones publicadas.

El commit candidato del procedimiento es `3dddf234cd4030fdd93bf9cfc8af3a788ee05604` del PR #93; no se infiere que sea el commit efectivo de cada servicio desplegado. El operador debe confirmar esas revisiones al cierre.

## Evidencia nueva de Render

Juanjo registró la publicación base y actualización con una instalación que seguía documento y convocatoria: cero avisos antes y uno después, motivo `nueva_version`, versión `a881c2ac…`, fuente `actualizacion.pdf`. Es evidencia de operación/backend aportada por el autor, no una observación de Elio de la campana del cliente. La repetición de publicación se acreditó en CI; el comentario no afirma dos ejecuciones públicas de la actualización.

Fuente: https://github.com/WillimasRusbelths/WILLAKUY/pull/93#issuecomment-7401234338

## Comprobación independiente de Elio

- `GET /api/v1/publicaciones/ensayo-avisos-willakuy`: HTTP 200. La ficha corresponde a la actualización, versión `a881c2ac3ff02cc84384df83b032135395eaa98d407ce64ff068883aa051921e`.
- Descarga pública de `https://willakuy-web.onrender.com/fixtures/ensayo-avisos/actualizacion.pdf`: bytes con ese SHA-256, igual al inventario versionado. PDF de una página: «Horario sintético actualizado de atención: 10:00 a 13:00». Se conserva la relación fuente/versión.
- En Flutter, Explorar muestra cinco publicaciones. Se abrió la ficha «Ensayo sintético de avisos de WILLAKUY», con fuente de actualización y los dos controles de seguimiento.
- La instalación de prueba se creó por el flujo normal del cliente (401 inicial de sesión ausente, POST 201, consultas 200). No se registran cookies ni credenciales.
- Alta desde ambos controles de la ficha: PUT de documento y convocatoria, ambos 201. El listado real devolvió exactamente los dos alcances sobre la misma publicación y versión. Mis seguimientos mostró dos entradas.

- Tras recargar la página y volver a Mis seguimientos, los dos registros persistieron sin crear otra instalación. La igualdad de `altas.json` y `persistencia.json` incluye las fechas originales. Se pulsó «Dejar de seguir» en cada entrada: dos DELETE 204, lista vacía tanto por HTTP como en pantalla. No se hizo una publicación posterior para comprobar supresión de futuros avisos.

La instalación se creó después de la publicación: no se espera que reciba el aviso histórico de la instalación de Juanjo. No se usan sus credenciales ni se atribuye su aviso al navegador de Elio.

## Matriz de cierre

| Caso | Evidencia / resultado | Estado |
| --- | --- | --- |
| 35-01 Fuente de segunda versión | Ficha pública y PDF: versión/hash exactos, 10:00–13:00 | Comprobado por Elio |
| 35-02 Publicación y aviso único con doble alcance | Operación en Render registrada por Juanjo en #93 | Acreditado para backend; falta recorrido del mismo aviso en cliente |
| 35-03 Alta por documento y convocatoria desde web | Dos PUT 201, dos registros y pantalla Mis seguimientos | Comprobado por Elio |
| 35-04 Persistencia del seguimiento al recargar | Recarga real, misma instalación: mismos dos registros y fechas de alta; captura de Mis seguimientos | Comprobado por Elio |
| 35-05 Baja desde web | Dos acciones Dejar de seguir, dos DELETE 204, GET con items vacío y pantalla vacía | Comprobado por Elio |
| 35-06 Aviso al reabrir, ficha exacta, lectura y recarga | Hay prueba local en #81; falta observar un aviso real propio en cliente público | Pendiente |
| 35-07 Consulta citada y apertura de PDF desde Android real | Evidencia completa no localizada en los PR revisados | Pendiente de localizar/ejecutar |
| 35-08 Dependencias y revisión conjunta | 1.9 sigue parcial en #94; 3.4 no declarada cerrada en #78 | Pendiente |

## Evidencia Android revisada

Se buscaron PR relacionados con Android y se revisaron #68, #77 y #81, junto con sus guías. El usuario indica que existe evidencia en el repositorio, pero no proporcionó PR/rama/archivo. No se descarta su existencia en otra ubicación; no se inventa su contenido.

- #77, `docs/00-gestion/entrega-jhonathan-piloto-2-4.md`: Samsung Galaxy A56, Android 15; acredita instalación y una consulta sin evidencia. Expresamente no acredita cita, PDF ni recorrido completo.
- #81, `docs/00-gestion/entrega-williams-3-3.md`: compilación Android y Chromium/HTTP local aprobados; deja pendiente el teléfono MTN NX3, Android 16, por datos móviles.
- Las capturas de un navegador de escritorio o una compilación APK no se cuentan como prueba de teléfono.

## Pendientes concretos para cerrar

1. Localizar la evidencia de Android indicada por el usuario y contrastar APK/commit, dispositivo, origen, consulta citada, PDF, aviso, lectura persistente y baja. Si no existe completa, ejecutar los pasos faltantes en el teléfono con Williams.
2. Para la campana real, continuar con una instalación que ya recibió el evento (su titular realiza las acciones, sin compartir credenciales), o coordinar otro documento/versión sintética con el operador y activar los seguimientos antes de publicar. No volver a la base ni modificar PN12 para fabricar el evento. El script actual impide retroceder la versión activa y repetirla no genera un aviso para una instalación nueva.
3. Registrar apertura de la ficha desde el aviso, marcar leído, reabrir y confirmar persistencia; registrar baja y que una actualización posterior no genera un nuevo aviso para esa instalación.
4. Completar dependencias 1.9 y 3.4 y registrar revisión conjunta con evidencia. El checklist registra solo el cierre administrativo; la aceptación técnica original permanece abierta en #97.

No se contactó a integrantes ni se atribuyó conformidad humana. Las observaciones del ensayo anterior 1.9 conservan su informe en #94.

## Archivos del ensayo

- [Ficha y fuente actualizada](evidencia-elio-3-5/ficha.png).
- [Persistencia tras recargar](evidencia-elio-3-5/persistencia.png).
- [Baja de ambos alcances](evidencia-elio-3-5/bajas.png).
- Resultados HTTP públicos y traza de estados: `tecnologia/rag/tests/evaluation_respuestas/piloto_35/`. No incluye credenciales.

## Registro del cierre administrativo

El usuario solicitó «cierralo ya» tras recibir el informe de pendientes. Se registra su instrucción como cierre administrativo de la entrega de evidencia de Elio, con los pendientes técnicos separados en [#97](https://github.com/WillimasRusbelths/WILLAKUY/issues/97). No se atribuye conformidad del equipo ni ejecución de pruebas faltantes. La aceptación completa conserva sus criterios originales y depende de resolver ese seguimiento.
