# Operacion del piloto WILLAKUY en Render

Responsable de infraestructura: Jhonatan Conde Taquiri.
Estado: infraestructura publica verificada el 2026-12-01; pendiente de revision conjunta.

## 1. Requisitos antes de publicar

La revision elegida debe incluir:
- Perfil SQL: willakuy_rag.recuperacion_sql:crear_retriever.
- Migraciones documentales y de catalogo compatibles.
- Cliente Flutter del piloto.
- tecnologia/infra/arranque_render.py.
- tecnologia/infra/build_render_web.sh.
- Dockerfile.api con el comando de arranque.

La prueba local combino una exportacion del codigo SQL con los cambios
de infraestructura. No demuestra que esas ramas esten integradas en main.

Registrar el commit exacto publicado para API y web.
Usar solo datos sinteticos hasta contar con autorizacion del corpus.

## 2. PostgreSQL

- Seleccionar PostgreSQL 16 y comprobar el plan gratuito antes de crear.
- Elegir la misma region que la API.
- Verificar disponibilidad de la extension vector para las migraciones.
- Guardar la URL interna exclusivamente como secreto del servicio.
- Registrar la fecha efectiva de expiracion mostrada por Render.
- La base local probada usa pgvector; falta validar el entorno de Render.

DATABASE_URL debe usar el controlador postgresql+psycopg.
Conservar usuario, clave, host, puerto, base y parametros de conexion.
No publicar la URL en Git, capturas, comentarios ni logs.

## 3. Servicio API Docker

Configuracion prevista:
- Root Directory: vacio.
- Dockerfile Path: tecnologia/infra/Dockerfile.api.
- Docker Build Context: raiz del repositorio.
- Comando de inicio personalizado: vacio; utilizar CMD del Dockerfile.
- Health Check Path: /api/v1/salud.
- Seleccionar y comprobar el plan gratuito.

Variables:
- DATABASE_URL: conexion interna, como secreto.
- WILLAKUY_RAG_FACTORY: willakuy_rag.recuperacion_sql:crear_retriever
- RAG_CORPUS: piloto
- WILLAKUY_CORS_ORIGINS: origen HTTPS exacto de la web publicada.

El arranque utiliza PORT del entorno; si falta, utiliza 8000.
No configurar rutas de modelos E5 para este perfil SQL.
La integracion de Groq y OCR requiere sus adaptadores y configuracion
validados por sus responsables; esta guia no acredita esa integracion.

## 4. Sitio estatico Flutter

Configuracion prevista:
- Root Directory: vacio.
- Build Command: bash tecnologia/infra/build_render_web.sh
- Publish Directory: tecnologia/app/build/web
- API_BASE_URL: https://willakuy-web.onrender.com

API_BASE_URL se incorpora al compilar.
Cambiarla requiere volver a construir la web.
Nunca colocar claves de Groq, Mistral o la base de datos en el frontend.

El script descarga Flutter 3.35.7 y verifica el SHA-256 indicado
en el manifiesto oficial. Requiere Linux x86_64, Python 3, curl,
git, tar, xz, unzip y las dependencias necesarias de Flutter.

La compilacion completa paso en un contenedor local preparado.
Falta comprobar esas herramientas en el entorno de build de Render.

## 5. Migraciones y arranque

El arranque:
1. Valida PORT y presencia del perfil SQL.
2. Abre una conexion PostgreSQL.
3. Intenta adquirir el bloqueo asesor 57494004.
4. Ejecuta Alembic upgrade head, con limite de 600 segundos.
5. Libera el bloqueo.
6. Inicia Uvicorn solo si las migraciones terminaron correctamente.

Si el bloqueo esta ocupado, sale con codigo 1.
Si Alembic falla, sale con codigo 1 y no inicia la API.
Los detalles del subprocess de migracion no se imprimen en los logs.
Un operador debe diagnosticar el fallo sin exponer credenciales.

El bloqueo coordina los arranques que usan este mismo mecanismo.
No protege frente a migraciones manuales que omitan el bloqueo.

## 6. Lista de comprobacion publica

- Registrar URL de API, URL de web y commits desplegados.
- Comprobar GET /api/v1/salud: HTTP 200.
- Verificar CORS con el origen real permitido y otro no autorizado.
- Abrir la web y comprobar solicitudes a la API correcta.
- Probar consultas y fuentes con el corpus sintetico.
- Distinguir disponibilidad SQL de generacion y OCR.
- Probar recuperacion del servicio tras inactividad.
- Registrar resultados reales; no cerrar 1.8 solo por terminar el build.

## 7. Respaldo y recuperacion

Responsable: Jhonatan Conde Taquiri.
Antes de la demostracion, registrar:
- Fecha de creacion y expiracion efectiva de PostgreSQL.
- Ubicacion autorizada del respaldo.
- Fecha y revision de la ultima copia.
- Resultado de restauracion en una base aislada.
- Procedimiento para recrear el entorno al expirar la base.

Reutilizar el flujo de respaldo y restauracion existente,
verificando su compatibilidad con las nuevas tablas del piloto.
Los archivos temporales del contenedor no constituyen un respaldo.

Ante un fallo de despliegue, conservar la base y diagnosticar.
No ejecutar downgrade ni borrar tablas como recuperacion automatica.
Una version anterior de la API solo puede reutilizarse si es compatible
con el esquema y la configuracion presentes.

## 8. Evidencia disponible

Consultar evidencia-piloto-nube-1-8-jhonathan.md.
Las comprobaciones registradas son locales.
La evidencia publica complementaria se registra en la seccion 9. El cierre requiere revision conjunta.


## 9. Actualizacion del entorno publico - 2026-12-01

- Backend desplegado: 008a51f.
- Frontend desplegado: 02c5b5c.
- PostgreSQL 16, plan Free.
- Migracion confirmada: 0006_avisos_publicacion.
- RAG_CORPUS: piloto.
- WILLAKUY_LLM_ENABLED: true.
- Proxy Rewrite: /api/v1/* hacia
  https://willakuy-api.onrender.com/api/v1/*
- Flutter recompilado para utilizar el origen web.
- GET y POST verificados.
- CORS del origen permitido verificado.
- Cookies HttpOnly, Secure y SameSite=Strict verificadas.
- Avisos sin sesion: HTTP 401.
- Avisos con sesion: HTTP 200.

Evidencia detallada:
[evidencia-render-publico-1-8-jhonathan.md](evidencia-render-publico-1-8-jhonathan.md).

La carga del corpus corresponde a Juanjo.
La aceptacion 1.9 corresponde a Elio.
No se acredita todavia la generacion publica con citas.