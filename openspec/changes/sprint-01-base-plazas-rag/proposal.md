# Proposal

## Why

Quedan nueve semanas y main contiene herramientas y carpetas, pero ningún flujo
ejecutable. El equipo necesita un primer recorrido integrado para que cinco
integrantes avancen sobre contratos comunes y comprueben temprano plazas y RAG.

## What Changes

- Construir un entorno reproducible de API, PostgreSQL y cliente Flutter web,
  con pruebas y comprobación de disponibilidad.
- Importar una muestra estructurada pequeña y consultar una plaza con fuente y vigencia.
- Ingerir un PDF con texto, conservar páginas y procedencia, e indexarlo para
  recuperar fragmentos mediante embeddings reales.
- Mostrar en Flutter plazas, detalle y evidencia documental recuperada con su página.
- Coordinar cinco entregas pequeñas mediante contratos, responsables y revisores.

Fuera de este incremento: generación de respuestas RAG, grafo conversacional,
OCR, acervo general, Android completo, WhatsApp, caché y despliegue institucional.
Estas funcionalidades mantienen su lugar en el plan del MVP1 según prioridad;
el primer sprint no pretende entregar toda la plataforma.

## Capabilities

### New Capabilities

- `desarrollo-reproducible`: arranque, salud y verificación del entorno de desarrollo.
- `consulta-plazas`: importación mínima y consulta pública de registros vigentes con fuente.
- `recuperacion-documental`: ingesta con procedencia y recuperación de fragmentos citables.
- `cliente-consulta`: recorrido web de plazas y búsqueda de evidencia documental.

### Modified Capabilities

Ninguna; no hay especificaciones existentes en main.

## Impact

Implementación objetivo en `tecnologia/backend/`, `tecnologia/app/`,
`tecnologia/infra/` y el módulo existente `tecnologia/rag/`.
Nuevos manifiestos y lockfiles, migraciones, contrato `docs/api/openapi.yaml`,
instrucciones de arranque y comprobaciones de CI. FastAPI y PostgreSQL/pgvector
proveerán contratos compartidos; el modelo de embeddings se selecciona y registra
antes de indexar. No se requiere LLM generativo para aceptar recuperación en S1.

Los acuerdos de RAG y nueve semanas vienen del usuario. Corpus, proveedor, hosting
y validación institucional no se presentan como aprobados; la muestra sintética
permite probar el flujo mientras Elio confirma los documentos autorizados.
