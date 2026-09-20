# Proposal

## Why

WILLAKUY necesita una base técnica mínima y reproducible antes de construir el
dominio del piloto. Este cambio permite que el equipo valide en la primera semana
la comunicación Flutter–FastAPI–PostgreSQL y el flujo de migraciones, sin mezclar
todavía decisiones institucionales ni funciones del producto.

## What Changes

- Crear la estructura mínima para una API FastAPI y un cliente Flutter web dentro
  del repositorio, manteniendo separados cliente, API, infraestructura y docs.
- Exponer `GET /health/live` para vida del proceso y `GET /health/ready` para
  disponibilidad de la API con PostgreSQL.
- Añadir configuración validada por entorno, ejemplos inocuos y errores sin
  secretos; una configuración inválida impedirá arrancar la API.
- Proveer PostgreSQL y la API mediante Docker Compose, con comprobaciones de salud
  observables sin bloquear indefinidamente el inicio HTTP de la API mientras se
  espera que PostgreSQL esté saludable.
- Inicializar SQLAlchemy/Alembic y demostrar que una base vacía puede alcanzar la
  revisión de migración actual, sin crear tablas del dominio.
- Mostrar en Flutter un estado real de conexión con la API: carga, éxito, error y
  reintento, con URL configurable y sin respuesta hardcodeada.
- Documentar requisitos, arranque y verificación desde un clon limpio, y añadir CI
  básica para análisis y pruebas de API y cliente.
- Registrar decisiones de arquitectura y el plan de 13 semanas como documentación
  compartida.
- No incluye convocatorias, oportunidades, administración, Firebase, datos de
  demostración productivos, despliegue ni integraciones de IA. Tampoco incluye OCR,
  RAG, WhatsApp, alertas, Firestore, Redis, microservicios, pgvector o LangGraph.

## Capabilities

### New Capabilities

- `arranque-reproducible`: Arranque y verificación del esqueleto Flutter–FastAPI–PostgreSQL, incluidos health checks, configuración válida, migraciones base, degradación visible y CI mínima.

### Modified Capabilities

Ninguna; el repositorio no contiene especificaciones de capacidades previas.

## Impact

- Nuevas áreas previstas: `apps/api/`, `apps/client/`, infraestructura Compose,
  workflow de CI y documentación de arranque.
- Nuevos contratos HTTP públicos limitados a `/health/live` y `/health/ready`.
- Dependencias de desarrollo: toolchains de Python, Flutter y Docker Compose con
  versiones compatibles documentadas y fijadas durante la implementación.
- No hay cambio incompatible: aún no existe producto implementado ni contrato de
  dominio que migrar.
