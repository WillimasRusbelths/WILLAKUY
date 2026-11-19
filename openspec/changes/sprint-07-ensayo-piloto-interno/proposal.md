## Why

El Sprint 6 verificó la restauración en bases temporales. Antes de preparar
el piloto de la DREA, el equipo necesita repetir un ensayo con la aplicación
desplegada internamente y comprobar sus recorridos desde un clon limpio.

## What Changes

- Preparar un perfil reproducible de Docker Compose para el ensayo interno
  de Flutter web, FastAPI, PostgreSQL/pgvector y E5.
- Cargar plazas y documentos sintéticos mediante los importadores existentes.
- Verificar por HTTP y con navegador la plaza, la fuente documental correcta
  y la continuidad de plazas durante un fallo de E5.
- Registrar configuración no sensible, commit, versiones, resultados y
  capturas del ensayo.

## Capabilities

### Modified Capabilities

- `desarrollo-reproducible` — ensayo interno de despliegue con evidencia y
  verificación de disponibilidad SQL y documental.

## Impact

El trabajo previsto afecta infraestructura de ensayo, verificación de API,
RAG y navegador, además de la documentación operativa. Se conservan los
contratos vigentes, las migraciones y el modelo E5 fijado. El ensayo usa
muestras sintéticas y servicios enlazados a loopback. El entorno de la DREA,
el corpus institucional y las aceptaciones pendientes de S3 y S4 tienen
seguimiento propio.

[Plan y responsabilidades](../../../docs/00-gestion/sprint-07.md).
