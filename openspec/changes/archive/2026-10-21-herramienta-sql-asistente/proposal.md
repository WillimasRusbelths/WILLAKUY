# Proposal

## Why

S1 dejó consultas de plazas fiables en PostgreSQL, pero el backend todavía no
ofrece una herramienta interna y validada que el futuro asistente pueda invocar.
Juan necesita preparar esa integración y sus controles de operación antes de que
Henry conecte interpretación de preguntas o un grafo conversacional.

## What Changes

- Añadir una herramienta interna de Python con tres operaciones permitidas:
  consultar catálogos de UGEL, listar plazas y consultar detalle público por ID.
- Reutilizar las consultas de `willakuy_backend.plazas` y sus schemas públicos;
  vigencia y resultados proceden de SQL, con fecha actual de America/Lima.
- Validar argumentos estructurados y rechazar operaciones, campos y tipos no
  permitidos antes de acceder a la DB. No aceptar SQL, tablas, orden, fecha ni
  resultados propuestos por el llamador.
- Separar la habilitación de esta herramienta de la disponibilidad de DB/API:
  deshabilitada por defecto; consultas de solo lectura y tiempo acotado cuando
  el operador la habilita explícitamente.
- Entregar resultados estructurados y errores estables sin credenciales,
  mensajes internos de DB ni datos privados, distinguiendo vacío de fallo.
- Documentar el contrato interno para Henry y comprobar su comportamiento con
  PostgreSQL 16/pgvector y regresión del contrato HTTP existente.

El usuario eligió expresamente una herramienta interna sin endpoint público nuevo.
Este cambio no implementa mensajes del asistente, interpretación LLM, LangGraph,
generación RAG, autenticación Firebase, Flutter ni WhatsApp. No reabre S1 ni
declara iniciado un nuevo sprint común sin planificación del equipo.

## Capabilities

### New Capabilities

- `consulta-sql-asistente`: invocación interna controlada de consultas públicas
  de plazas mediante argumentos tipados, operación de solo lectura y errores
  seguros para un consumidor del asistente.

### Modified Capabilities

Ninguna. `consulta-plazas` conserva importación, vigencia, filtros y detalle
actuales; la nueva capacidad regula cómo los consume una herramienta interna.
El contrato HTTP y la recuperación documental mantienen sus requisitos.

## Impact

- Implementación prevista en `tecnologia/backend/src/willakuy_backend/`, con
  módulo de herramienta y extensión explícita de configuración. No duplicar el
  SQL ni importar FastAPI desde la herramienta.
- Pruebas propias en `tecnologia/backend/tests/`, usando el workspace/lockfile,
  PostgreSQL de pruebas y runner ya existentes; sin dependencias nuevas previstas.
- Contrato nuevo en `docs/api/asistente-sql-interface.md` y actualización de
  documentación operativa del backend durante implementación. No modificar
  `docs/api/openapi.yaml`, `rag-interface.md` ni migraciones en este incremento.
- Juan Josué es responsable propuesto; Henry revisa la interfaz consumidora y
  el backend; Jonathan revisa la configuración operativa. Son revisiones
  pendientes, no aprobaciones atribuidas ni solicitudes enviadas automáticamente.
- La herramienta se construye y acepta aisladamente sin esperar al grafo de
  Henry. La conexión conversacional posterior necesitará otra tarea y su propia
  revisión de acceso, privacidad y aceptación.

La autorización de corpus institucional, Overleaf y el despliegue del piloto
siguen fuera de esta entrega. Las pruebas usan registros sintéticos identificados.
