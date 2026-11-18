## Why

WILLAKUY puede cargar un corpus y consultar sus fuentes, pero el equipo aún
necesita comprobar que recupera sus datos tras restaurar un respaldo. Un ensayo
reproducible con la base del Sprint 5 adelanta esa comprobación para el piloto DREA.

## What Changes

- Definir un procedimiento de respaldo y restauración sobre una base nueva.
- Contrastar migración, plazas, corpus, versiones y fuentes antes y después.
- Ejecutar desde Flutter una consulta de plaza y otra de evidencia en el entorno
  restaurado, y conservar el resultado del ensayo.
- Comprobar el rechazo de un respaldo inválido y de un destino que ya contiene datos.

## Capabilities

### Modified Capabilities

- `desarrollo-reproducible` — respaldo y restauración de datos con comprobaciones
  de integridad y verificación desde el cliente web.

## Impact

Infraestructura, pruebas de API, recuperación RAG, aceptación web y guía operativa.
El ensayo usa el contrato HTTP, migraciones, modelo E5 y lote sintético vigentes.
El despliegue institucional y la aceptación generativa se registran en sus
respectivos cambios.
