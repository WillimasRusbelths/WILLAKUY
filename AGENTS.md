# Reglas de trabajo para WILLAKUY

Este archivo aplica a todo el repositorio. Conserva el trabajo existente y sigue
los artefactos OpenSpec del cambio activo antes de modificar código.

## Fuente de verdad y alcance

- Lee `openspec/config.yaml`, la propuesta, las especificaciones, el diseño y las
  tareas del cambio activo antes de implementar.
- Usa `WILLAKUY_BASE_SDD_13_SEMANAS.md` y `docs/` como contexto del producto. Si
  una decisión nueva contradice una especificación aprobada, documenta el conflicto
  y no lo resuelvas ampliando el alcance silenciosamente.
- Implementa únicamente el cambio activo. No adelantes pantallas, tablas,
  integraciones ni abstracciones de cambios futuros.
- Para `bootstrap-willakuy` quedan fuera el dominio de convocatorias, Firebase,
  LLM, OCR, RAG, WhatsApp, alertas, Firestore, Redis, microservicios, pgvector y
  LangGraph.

## Seguridad y datos

- Nunca confirmes credenciales, tokens, claves privadas ni archivos `.env` reales.
  Los ejemplos deben contener solo nombres y valores locales inocuos.
- No añadas bypasses de autenticación, respuestas hardcodeadas ni fixtures a rutas
  o builds de producción. Los dobles de prueba viven únicamente en tests.
- No uses datos sintéticos como si fueran publicaciones reales y no almacenes DNI,
  CV u otros datos personales de postulantes.
- Los errores y logs no deben revelar secretos ni cadenas de conexión completas.

## Comprobaciones

Usa los comandos que correspondan a los archivos ya presentes. En Windows, si la
política de PowerShell bloquea `openspec.ps1`, usa el wrapper instalado
`openspec.cmd` sin cambiar la política global.

```text
# Desde la raíz del repositorio
openspec.cmd status --change bootstrap-willakuy
openspec.cmd validate bootstrap-willakuy --type change --strict --no-interactive
docker compose config
docker compose up --build

# Desde apps/api en Windows, sin requerir Activate.ps1
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m alembic upgrade head

# Desde apps/client
flutter analyze
flutter test
```

Documenta comandos omitidos y su motivo. No afirmes que una comprobación pasó si
no se ejecutó. No actualices herramientas globales ni hagas commit, push, merge o
despliegue salvo solicitud explícita.

## Criterio de terminado

Una tarea termina cuando cumple sus escenarios, pasa las pruebas aplicables, no
introduce secretos y puede ser reproducida o revisada por otro integrante. La IA
acelera trabajo mecánico, pero no reemplaza pruebas, revisión ni evidencia.
