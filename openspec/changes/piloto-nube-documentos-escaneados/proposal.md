# Piloto en la nube para consultar documentos escaneados

## Why

El piloto de WILLAKUY debe responder preguntas sobre los PDF escaneados de la DREA con citas verificables, desde la web y Android. El equipo necesita demostrar el recorrido con el sistema actual, sin ejecutar modelos en sus computadoras ni contratar planes de pago.

## What Changes

- Incorporar OCR en la ingesta operada por el equipo. Extraer una vez por versión con Mistral OCR 3, guardar texto por página y buscar mediante PostgreSQL en el perfil de nube.
- Conectar el generador documental existente a GroqCloud con `openai/gpt-oss-20b`. Mantener el contrato de respuesta con citas, la abstención y el modo degradado con fragmentos.
- Adaptar el prototipo al Flutter existente. Entregar primero consulta con fuentes en la web, después Android instalable y el catálogo de publicaciones con fichas que agrupan documentos verificados de una convocatoria.
- Permitir seguir documentos o convocatorias, y consultar al abrir la app los avisos pendientes sobre actualizaciones verificadas. El piloto usa seguimientos por instalación, con una credencial emitida por la API.
- Publicar un entorno de demostración en Render Free con despliegue desde el repositorio. Usar únicamente las cuotas gratuitas disponibles de Mistral y Groq.
- Dejar para una futura decisión push, Firebase, recordatorios, correo y distribución pública en tiendas. Los expedientes personales se abren en SIDWARI mediante un enlace oficial.

## Capabilities

### New Capabilities

- `seguimiento-publicaciones` — suscripciones por instalación y avisos internos de cambios verificados.

### Modified Capabilities

- `recuperacion-documental` — ingesta de escaneos, búsqueda sin embeddings en el perfil de nube, fichas y generación con evidencia.
- `cliente-consulta` — recorrido adaptable con citas, Android y navegación a catálogo y avisos.
- `desarrollo-reproducible` — perfil de despliegue gratuito con migraciones, diagnóstico y restauración de la demostración.

## Impact

- Extiende el checkout existente de Flutter, FastAPI, RAG, PostgreSQL, Alembic y CI. El importador SQL de plazas y sus reglas de vigencia siguen siendo la fuente de plazas.
- Añade migraciones y rutas de catálogo, seguimiento y avisos. Las rutas públicas actuales de plazas y consulta documental conservan sus cuerpos y códigos.
- El trabajo del equipo se divide en tres hitos de un mismo cambio. El primero usa escaneos sintéticos identificados. El corpus institucional depende de autorización para enviarlo al OCR y usar sus fragmentos en Groq.
- El último ensayo local y su evidencia siguen registrados en S7. La asignación de los hitos a sprints, las fechas y la disponibilidad de cuentas se confirman en la planificación del equipo.
