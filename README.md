# WILLAKUY

Consulta de plazas y evidencia documental del MVP1. El primer sprint integra
FastAPI, PostgreSQL 16/pgvector, recuperación E5 multilingüe real y Flutter web.
La aplicación recupera fragmentos con documento, versión, página y fuente.
S2 estabiliza preparación E5, disponibilidad y consultas/reintentos sin duplicados.
La generación de respuestas se implementará en otro cambio del MVP1.

La herramienta interna SQL del asistente está integrada mediante el PR #9:
permite consultar catálogos, listado y detalle público desde Python con controles
de solo lectura. Su conexión al asistente conversacional requiere otro cambio.

- [Arranque desde un clon limpio](docs/00-gestion/arranque-s1.md)
- [Cierre de S1, pruebas y evidencia](docs/00-gestion/cierre-s1.md)
- [Objetivo y entregas del sprint](docs/00-gestion/sprint-01.md)
- [Constitución técnica y roles](docs/00-gestion/constitucion-mvp1.md)
- [Alcance del MVP1](docs/01-analisis-de-sistema/01-alcance-mvp1.md)
- [Contrato HTTP](docs/api/openapi.yaml) y [contrato interno RAG](docs/api/rag-interface.md)
- [Especificaciones vigentes](openspec/specs/)
- [Archivo del cambio S1](openspec/changes/archive/2026-10-19-sprint-01-base-plazas-rag/)
- [Consulta SQL interna: contrato](docs/api/asistente-sql-interface.md), [evidencia y cierre](docs/00-gestion/evidencia-herramienta-sql-juan.md) y [archivo del cambio](openspec/changes/archive/2026-10-21-herramienta-sql-asistente/)
- [Base para el siguiente sprint](docs/00-gestion/siguiente-sprint.md)
- [S2 cerrado: acta, pruebas y evidencia](docs/00-gestion/cierre-s2.md)
- [Plan histórico de S2: estabilización documental](docs/00-gestion/sprint-02.md)
- [Planificación S3: respuestas documentales con citas — 0/15 tareas](docs/00-gestion/sprint-03.md)
- [Planificación S4 en paralelo con S3: asistente de plazas con SQL](docs/00-gestion/sprint-04.md)
- [S5 cerrado: corpus documental y fuentes](docs/00-gestion/cierre-s5.md) · [Plan histórico de S5](docs/00-gestion/sprint-05.md)
- [S6 cerrado: respaldo y restauración para el piloto](docs/00-gestion/cierre-s6.md) · [Plan histórico de S6](docs/00-gestion/sprint-06.md)
- [Sprint 7: ensayo del piloto interno](docs/00-gestion/sprint-07.md)
- [Instrucciones para agentes](AGENTS.md)

Código en `tecnologia/backend/`, `tecnologia/rag/` y `tecnologia/app/`; entorno y
aceptación en `tecnologia/infra/`. Python comparte el workspace y `uv.lock` de la
raíz. Las muestras sintéticas se reservan para pruebas e ingesta explícita;
no hay respuestas de ejemplo como fallback de producción.

OpenSpec 1.14.1 está inicializado. Conservar `.agents/`, `.claude/`, `.opencode/`
y `openspec/` en sus rutas estándar; no reinicializar herramientas para arrancar.
