# Diseño del piloto en la nube

## Context

Flutter Web consume FastAPI desde `API_BASE_URL`. El backend expone búsqueda, respuesta documental, disponibilidad y plazas. El esquema RAG actual exige un vector por fragmento y el Compose local monta E5. El contrato de generación ya transporta citas y fuentes en errores recuperables.

## Goals / Non-Goals

**Objetivos.** Demostrar el ciclo PDF escaneado a cita verificable y, al final, actualización verificada a aviso en el teléfono. Mantener un solo backend, una sola base y el proyecto Flutter compartido.

**Límites.** Los hitos usan el entorno gratuito y un operador que incorpora versiones. El seguimiento eventual cubre cambios publicados en WILLAKUY. Firebase, push, correo, recordatorios, sincronización entre instalaciones, cuenta pública, carga pública de PDF y rastreo automático quedan en el backlog.

## Decisions

### Ingesta y búsqueda

- Agregar un perfil de nube explícito. La migración incorpora publicaciones, versiones y pasajes de búsqueda textual con índice GIN y diccionario español. Usar número de publicación normalizado para coincidencias exactas y ordenar el texto por relevancia. El esquema anterior exige vectores, por lo que el perfil nuevo guarda pasajes en un espacio sin ese requisito y la migración es aditiva.
- Para incorporar un PDF, un operador proporciona el archivo, referencia estable, enlace oficial, metadatos y autorización. Calcular SHA-256 y reservar la combinación documento/versión con exclusión de solicitudes concurrentes. Extraer por OCR 3 fijado a `mistral-ocr-2512`, guardar número de página desde 1 y material extraído antes de publicar. Conservar la versión activa si falla OCR. Ante un timeout de resultado incierto, dejar el intento en revisión del operador y evitar reenvíos automáticos. Mantener la URL original y, para pruebas sintéticas, una copia de referencia accesible.
- Registrar estado de revisión por página. Excluir pasajes pendientes de revisión de la evidencia utilizable. Revisar manualmente fechas, identificadores y tablas de calidad dudosa contra el original. La publicación activa y los vínculos de convocatoria quedan a cargo del operador.
- El flujo gratuito empieza con búsqueda textual. Se revisará si las pruebas muestran fallos de recuperación con texto OCR correcto. Las plazas proceden del importador y el servicio SQL vigentes.

### Generación y contratos

- Reusar el adaptador de chat sobre HTTPS con GroqCloud y `openai/gpt-oss-20b`. Pedir JSON con esquema estricto para afirmaciones y referencias. Validar en servidor estructura, IDs de fuentes y procedencia. El proveedor recibe únicamente la pregunta y los pasajes necesarios de un corpus permitido.
- Mantener `/api/v1/documentos/{disponibilidad,buscar,responder}` y las rutas de plazas. La disponibilidad del perfil mide la búsqueda SQL y la publicación, con independencia de los proveedores de nube. En generación, mantener la distinción del contrato entre 429 por concurrencia local y 503/504 del proveedor. Conservar evidencia disponible en errores y evitar invocar el modelo cuando no hay evidencia.
- Añadir rutas paginadas de catálogo y detalle para publicaciones y convocatorias. Juanjo coordina en OpenAPI filtros `tipo`, `anio`, `ugel`, consulta textual, identificadores, estados y acceso a fuente. Cada publicación tiene una identidad estable y vuelve a su misma ficha desde el chat, catálogo o aviso.

### Avisos por instalación

- Emitir una credencial opaca aleatoria por instalación por HTTPS. Almacenar su hash en el servidor. Flutter conserva la credencial en almacenamiento seguro de Android y el entorno web usa una credencial HttpOnly, Secure y con política de origen validada. Diseñar en conjunto el transporte web y comprobarlo con los orígenes de Render, usando un proxy del mismo origen si lo requiere la política del navegador. Retirar datos de la credencial de logs y URLs. El historial pertenece a esa instalación.
- Al publicar una actualización verificada se registra un evento con una clave estable y el conjunto de seguimientos elegibles. El trabajo se confirma en una sola transacción de base de datos. Usar unicidad para evento y destinatario, incluso si coinciden seguimiento de documento y de convocatoria. La baja impide avisos futuros.
- Flutter consulta los avisos al iniciar y al regresar a primer plano. Una acción explícita marca un aviso como leído. La ficha y la fuente oficial se abren desde el aviso. Un fallo de carga mantiene la última vista válida y permite volver a intentar.

### Operación

- Render Static Site para Flutter Web y un Web Service Docker gratuito para FastAPI con puerto `PORT`, más PostgreSQL 16 gratuito con URL interna. Reusar el Dockerfile, comprobar `vector` para el historial de migraciones y usar GitHub CI para análisis y compilación. Las migraciones se ejecutan mediante un paso controlado de arranque o desde un runner autorizado, con bloqueo entre ejecuciones, porque el comando previo al despliegue de Render requiere un plan de pago.
- Confirmar que las tres cuentas mantienen plan gratuito, que Mistral permite OCR 3 en la organización y que sus límites admiten el lote. Limitar páginas y solicitudes, usar timeouts y registrar consumo sin almacenar preguntas, credenciales o extractos en logs. Ante 429, informar cuota agotada y dejar la ingesta pendiente o mostrar evidencia recuperada según el proveedor.
- Inicialmente, incorporar PDF mediante una operación autenticada del equipo. Guardar fuente oficial y evidencia persistente. Si se requiere guardar originales, hacerlo en almacenamiento institucional autorizado antes de recibirlos. El contenedor usa espacio temporal para procesamiento.

## Risks / Trade-offs

- Render Free suspende la API tras inactividad y su base expira a los 30 días. Registrar la expiración, descargar respaldos con el flujo existente, comprobar una restauración antes de la demo y poder reprovisionar con un lote sintético.
- Un proveedor puede restringir una función del plan gratuito. Si ocurre, registrar el bloqueo, mantener las pruebas independientes y pedir una decisión antes de contratar otro plan. [Render Free](https://render.com/docs/free) · [Límites de Mistral](https://help.mistral.ai/en/articles/698531-why-am-i-hitting-api-rate-limits-and-how-do-i-increase-them) · [Límites de Groq](https://console.groq.com/docs/rate-limits)
- Un OCR correcto puede contener términos diferentes a la consulta. Medir respuesta por identificador y por paráfrasis. Registrar fallos de OCR frente a fallos de recuperación en la misma matriz.
- El uso de muestras oficiales depende de autorización de expedición y tratamiento por los proveedores. La aceptación técnica puede completarse con escaneos sintéticos.

## Migration Plan

1. Crear el perfil y las migraciones aditivas en una base aislada. Probar upgrade en una copia representativa y comprobar regresión de plazas y búsqueda local.
2. Sembrar el corpus sintético mediante la misma operación que usará el operador. Publicar web y API desde una revisión aprobada. Abrir Android mediante un APK firmado de prueba, con el endpoint HTTPS del piloto.
3. Incorporar catálogo y avisos con sus pruebas de migración y aislamiento. Al revertir, volver a la versión anterior de web y backend, conservar las tablas aditivas y usar una restauración aislada si hay pérdida de datos.
