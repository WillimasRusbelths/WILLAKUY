# Evidencia — herramienta interna SQL de Juan

Cambio SDD: `herramienta-sql-asistente`. Rama: `codex/herramienta-sql-asistente`.
Base: `c57fe26`; commit de implementación y CI: consultar el PR de esta entrega.
Revisión de Henry y Jonathan pendiente. No se atribuyen firmas ni aceptación humana.

## Construcción independiente

- Contrato/modelos estrictos de tres operaciones; unión tipada de éxito/error.
- Configuración propia y deshabilitada por defecto, sin modificar Settings HTTP.
- Fachada Python asíncrona que reutiliza plazas y schemas de S1.
- Sesión/transacción propia en un hilo: PostgreSQL read-only y statement_timeout
  local parametrizado; mensajes de error fijos y UUID generado por llamada.
- Nuevos tests PostgreSQL en DB temporal propia mediante helper existente, sin
  cambiar runner, Compose, migraciones, rutas HTTP, motor RAG ni casos de Elio.

Contrato y comandos: `docs/api/asistente-sql-interface.md`.

## Comprobaciones locales ejecutadas

Python 3.12.0 y uv 0.11.7, dependencias fijadas por el `uv.lock` del workspace.
Instalación selectiva del backend: `uv sync --locked --package willakuy-backend
--group dev --python <ruta-python-3.12> --cache-dir tecnologia/backend/.local-tests/uv-cache`.
No se alteró el lockfile ni se instalaron dependencias globales del producto.

- Tests iniciales de contrato/configuración: 55 aprobados.
- `python -m pytest tecnologia/backend/tests -m 'not postgres' -q`:
  **106 aprobados, 25 deseleccionados** por el filtro explícito.
- Advertencia existente de Starlette/TestClient por httpx: visible, no ocultada.
- Ruff comprueba el código del backend y su formato; ver resultado final en PR.

No hay Docker/PostgreSQL 16 en este equipo. Las pruebas locales anteriores no
acreditan aceptación SQL ni se sustituyeron por PostgreSQL 18. Los nuevos tests
exigen PostgreSQL 16/pgvector real, y el workflow existente ya lo proporciona.
La comprobación remota se registrará después de la ejecución de CI del PR.

## Revisión y cierre

Las tareas 1.1 y 1.2 tienen implementación, documentación y pruebas locales.
Las tareas 2.1–3.1 necesitan la ejecución SQL/CI para completar toda su evidencia.
La tarea 3.2 permanece pendiente de revisión de otro integrante y resolución de
observaciones. No se archiva el cambio ni se fusiona el PR por terminar el código.
