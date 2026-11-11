## Why

La consulta de plazas ya tiene una herramienta SQL interna verificada. Falta
conectarla a un asistente de uso acotado desde Flutter. Este incremento puede
desarrollarse sobre main mientras se completa la aceptación generativa del Sprint 3.

## What Changes

- Interpretar un conjunto documentado de preguntas sobre plazas y convertirlas
  en operaciones tipadas de la herramienta SQL existente.
- Exponer la consulta mediante `POST /api/v1/asistente/plazas` en FastAPI y
  mostrar la respuesta en Flutter con datos, estado y fuente de SQL.
- Tratar por separado las solicitudes fuera del alcance, los resultados vacíos y
  los fallos de configuración, tiempo y disponibilidad.
- Validar el recorrido de navegador con PostgreSQL real y casos sintéticos.

## Capabilities

### New Capabilities

- `asistente-plazas` — interpretación acotada, consulta SQL y respuesta HTTP.

### Modified Capabilities

- `cliente-consulta` — flujo Flutter del asistente con resultados y estados.

## Impact

Backend, Flutter, OpenAPI y pruebas de aceptación. Se reutilizan los contratos
vigentes de plazas y el motor SQL. El entorno de aceptación usa fixtures
sintéticas. El despliegue a un canal público, el uso de LLM, LangGraph,
WhatsApp, memoria, consultas mixtas y la aceptación del PR #31 se gestionan
fuera de este incremento.

El usuario autorizó abrir S4 en paralelo. La distribución y el alcance técnico
de este plan son propuestas para el equipo. Fechas, disponibilidad y acuerdos
institucionales se registran cuando estén confirmados.
