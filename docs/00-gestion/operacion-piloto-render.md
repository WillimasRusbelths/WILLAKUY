# Operacion del piloto WILLAKUY en Render

## Acceso administrativo en validación

La API activa las rutas administrativas cuando se configuran
`WILLAKUY_ADMIN_GOOGLE_CLIENT_ID` y `WILLAKUY_ADMIN_ORIGIN`. El segundo valor
es el origen HTTPS exacto del portal, sin barra final ni ruta. El mismo origen
debe estar autorizado en Google Identity Services. El navegador usa el proxy
`/api` del portal y las cookies administrativas llevan `Path=/api/v1/admin`.

En un entorno autorizado, aplicar primero la migración `0007_acceso_administrativo`.
Ejecutar `willakuy-admin-bootstrap` desde el servidor con la conexión de ese entorno
y escribir el correo autorizado cuando el comando lo solicite. Registra una
autorización pendiente y la primera autenticación Google admitida la vincula por
`sub`. El comando no sustituye el acceso de un administrador configurado. Si se
pierde el último acceso, el responsable institucional debe comprobar la identidad,
autorizar una recuperación desde el servidor y registrar quién la ejecuta y cuándo.

Antes de habilitar el acceso al equipo, probar en navegador una cuenta autorizada
y una sin permiso. Confirmar que cerrar sesión y revocar otra cuenta invalidan
sus sesiones administrativas y que el portal público sigue accesible.

Responsable de infraestructura: Jhonatan Conde Taquiri.
Fecha de comprobacion publica: 2026-11-28.
Estado: despliegue publico verificado; entrega 1.8 pendiente de revision conjunta.

## 1. Entorno publicado

- Web: https://willakuy-web.onrender.com
- API: https://willakuy-api.onrender.com
- Salud: https://willakuy-api.onrender.com/api/v1/salud
- Rama: chore/jhonathan-integracion-render
- Commit publicado de API y web: 51854c4c8b232508e6f5bb2705617444dc292d2c
- PR de integracion: https://github.com/WillimasRusbelths/WILLAKUY/pull/76
- PR inicial de infraestructura: https://github.com/WillimasRusbelths/WILLAKUY/pull/73

La rama integra SQL y catalogo de Juanjo, recuperacion de Elio,
Flutter de Williams, Groq de Henry e infraestructura de Jhonatan.
El despliegue de esta rama no acredita su fusion en main.
Los commits posteriores de documentacion no sustituyen el commit probado.

Usar solo datos sinteticos hasta contar con autorizacion del corpus.

## 2. PostgreSQL

- Servicio: willakuy-db.
- PostgreSQL 16, region Oregon, plan Free.
- Creacion observada: 2026-11-28.
- Expiracion indicada por Render: 2026-12-28.
- Estado Available observado antes del despliegue.
- Las migraciones finalizaron correctamente durante el arranque publico.
- La revision 0004_catalogo_publicaciones fue consultada en la prueba local;
  no se realizo una consulta SQL directa de esa revision en Render.

DATABASE_URL se configura exclusivamente en el servicio API.
Debe usar el controlador postgresql+psycopg y la conexion interna.
No publicar su valor, contrasenas ni claves en Git o capturas.

## 3. Servicio API Docker

- Nombre: willakuy-api.
- Lenguaje: Docker.
- Rama: chore/jhonathan-integracion-render.
- Region: Oregon.
- Plan: Free.
- Root Directory: vacio.
- Dockerfile Path: tecnologia/infra/Dockerfile.api.
- Docker Build Context Directory: .
- Docker Command: vacio; utiliza el CMD del Dockerfile.
- Pre-Deploy Command: vacio.
- Health Check Path: /api/v1/salud.

Variables del servicio:

- DATABASE_URL: secreto de conexion interna; no se incluye su valor.
- WILLAKUY_RAG_FACTORY: willakuy_rag.recuperacion_sql:crear_retriever
- RAG_CORPUS: piloto
- WILLAKUY_LLM_ENABLED: true
- GROQ_API_KEY: clave privada; no se incluye su valor.
- WILLAKUY_CORS_ORIGINS: https://willakuy-web.onrender.com

El arranque utiliza PORT del entorno; si falta, utiliza 8000.
En el despliegue observado Uvicorn escucho en 0.0.0.0:10000.
Con WILLAKUY_LLM_ENABLED=true utiliza
willakuy_backend.piloto_nube:create_app.
Sin generacion habilitada utiliza willakuy_backend.api:create_app.

El perfil documental SQL no requiere descargar ni montar modelos E5.
La presencia de dependencias en la imagen no implica cargar esos modelos.

## 4. Sitio estatico Flutter

- Nombre: willakuy-web.
- Tipo: Static Site.
- Rama: chore/jhonathan-integracion-render.
- Root Directory: vacio.
- Build Command: bash tecnologia/infra/build_render_web.sh
- Publish Directory: tecnologia/app/build/web
- API_BASE_URL: https://willakuy-api.onrender.com

API_BASE_URL se incorpora al compilar; cambiarla requiere otra compilacion.
No agregar secretos de PostgreSQL, Groq ni Mistral al frontend.

El script descarga Flutter 3.35.7 y verifica el SHA-256 del manifiesto
oficial. Requiere Linux x86_64, Python 3, curl, git, tar, xz y unzip.
La ejecucion en Render verifico flutter.tar.xz: OK, compilo build/web
y termino con Your site is live.

## 5. Migraciones y diagnostico

El arranque:
1. Valida PORT y la configuracion del perfil SQL.
2. Abre una conexion PostgreSQL.
3. Intenta adquirir el bloqueo asesor 57494004.
4. Ejecuta Alembic upgrade head, con limite de 600 segundos.
5. Libera el bloqueo.
6. Inicia Uvicorn si las migraciones finalizaron correctamente.

Si el bloqueo esta ocupado, sale con codigo 1.
Si Alembic falla, sale con codigo 1 y no inicia la API.
El bloqueo coordina solo los arranques que usan este mecanismo.
No protege migraciones manuales que omitan el bloqueo.

Diagnostico:
- "Configure la fabrica SQL del piloto": revisar nombre y valor exactos
  de WILLAKUY_RAG_FACTORY y guardar la configuracion antes de desplegar.
- Script web inexistente: comprobar rama y Root Directory.
- Fallo de preparacion de base: revisar DATABASE_URL, controlador,
  credenciales vigentes, disponibilidad y region de la base.
- Fallo de migracion: investigar en un entorno controlado.
  El arranque no imprime la salida detallada de Alembic.
- Error CORS: comprobar el origen HTTPS exacto, sin barra final,
  y que el cambio este aplicado en el servicio API.
- "No hay evidencia suficiente" no demuestra un fallo de Groq:
  puede corresponder a una consulta sin fuentes recuperadas.

No imprimir secretos para diagnosticar ni deshabilitar TLS.
No ejecutar downgrade ni borrar tablas como recuperacion automatica.

## 6. Evidencia publica observada

El 2026-11-28 se comprobaron:

- API: migraciones completadas y Application startup complete.
- Render API: Your service is live.
- Salud publica: {"estado":"disponible"} observado en el navegador.
- Flutter Web: portada accesible desde la URL publica.
- Consulta: "¿Cuales son los requisitos de la convocatoria?"
- Request URL: https://willakuy-api.onrender.com/api/v1/documentos/responder
- Request Method: POST.
- Status Code: 200 OK.
- Origin de la peticion: https://willakuy-web.onrender.com
- Access-Control-Allow-Origin: https://willakuy-web.onrender.com
- Resultado visible: "No hay evidencia suficiente para responder esta consulta."

La peticion y sus cabeceras se comprobaron en Chrome DevTools.
No se transcribe el cuerpo JSON porque no se capturo su pestaña Response.

El origen permitido fue verificado en produccion.
El rechazo de otro origen se probo localmente; no se repitio en la nube.
La recuperacion tras inactividad no se ha probado de forma especifica.

## 7. Alcance de las pruebas y responsabilidades

La evidencia publica acredita publicacion, arranque, salud,
comunicacion Flutter-API y CORS para el origen configurado.

La llamada real a Groq realizada localmente uso evidencia sintetica
entregada directamente al servicio de generacion. Respondio la fecha
esperada y conservo F1. No acredita el recorrido publico SQL-Groq-web.

No se cargaron documentos de prueba en la base publica durante este ensayo.
No se acredita OCR real, respuesta publica con citas ni acceso al PDF.

- Tarea 1.8: entrega de infraestructura para revision conjunta.
- Tarea 1.9, Elio: aceptacion funcional desde la URL publica.
- Tarea 3.4, Jhonatan: respaldo, restauracion y recuperacion tras expiracion.
- Elio consolida tasks.md despues de la revision conjunta.

## 8. Respaldo y continuidad

Responsable: Jhonatan Conde Taquiri.
La base gratuita tiene expiracion indicada para 2026-12-28.
Los archivos temporales del contenedor no constituyen un respaldo.

En la tarea 3.4 se debe registrar ubicacion autorizada de la copia,
fecha, revision, restauracion en una base aislada y procedimiento de
recreacion del entorno. Verificar compatibilidad con documentos,
plazas, seguimientos y avisos.

Una version anterior de la API solo puede reutilizarse si es compatible
con el esquema y la configuracion presentes.

## 9. Evidencia complementaria

Consultar evidencia-piloto-nube-1-8-jhonathan.md para las pruebas locales
originales de puertos, perfil ausente, bloqueo, reinicio y fallo de migracion.

Esta guia agrega el resultado publico posterior y conserva la distincion
entre pruebas locales, despliegue y aceptacion funcional.

## 10. Candidato con seguimientos y avisos

El candidato `codex/juanjo-avisos-render` combina el entorno publicado de
Render con los PR #74 y #75. En PostgreSQL 16 se verificaron 92 pruebas de
contrato e integración, incluida la deduplicación de avisos. Un ensayo
adicional actualizó de `0004_catalogo_publicaciones` a
`0006_avisos_publicacion`, conservó una ficha previa y comprobó la cookie
con la fábrica de FastAPI del piloto. Falta verificar el candidato en Render.

1. En `willakuy-api`, desplegar la rama candidata sobre la base gratuita
   existente. Conservar el perfil SQL y las variables privadas. Confirmar
   que el arranque completó las migraciones y que `GET /api/v1/salud` devuelve
   200. Sin credencial, `GET /api/v1/avisos` debe devolver 401.
2. En `willakuy-web`, añadir una regla **Rewrite** de `/api/*` a
   `https://willakuy-api.onrender.com/api/*` antes de una eventual regla
   general. Confirmar que `GET https://willakuy-web.onrender.com/api/v1/salud`
   devuelve 200 JSON en ese mismo origen. Configurar
   `API_BASE_URL=https://willakuy-web.onrender.com` y recompilar Flutter.
   [Configuración de reescrituras en Render](https://render.com/docs/redirects-rewrites)
3. Desde el origen web y usando datos sintéticos, comprobar
   `POST /api/v1/instalaciones` con `{"transporte":"cookie"}`. El navegador
   debe recibir la cookie `HttpOnly`, `Secure` y `SameSite=Strict`. En la
   misma sesión, `GET /api/v1/avisos` debe cambiar de 401 a 200. Registrar
   estados HTTP y atributos de la cookie sin guardar su valor.
4. Cuando esté disponible la campana de Flutter (3.3), verificar dos
   instalaciones aisladas y un solo aviso al volver a abrir la app después
   de publicar dos veces la misma versión sintética. Registrar el commit
   publicado, la versión del esquema y el resultado con Elio.
No modifica el checklist compartido ni acredita aprobacion del PR.
