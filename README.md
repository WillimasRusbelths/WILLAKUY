# WILLAKUY

Plataforma de consulta de plazas de trabajo y prácticas del piloto DREA, con
asistente y RAG documental respaldado por fuentes oficiales.

El MVP1 incluye RAG y se planifica en nueve sprints semanales compartidos.
Actualmente este repositorio contiene herramientas, estructura y planificación;
la aplicación y su CI todavía deben implementarse. La primera entrega objetivo
es consultar una plaza y recuperar un fragmento de PDF con página y fuente.

- [Constitución técnica y roles](docs/00-gestion/constitucion-mvp1.md)
- [Alcance del MVP1](docs/01-analisis-de-sistema/01-alcance-mvp1.md)
- [Plan de nueve semanas](docs/00-gestion/plan-9-semanas.md)
- [Sprint 01: tareas, ramas y cómo empezar](docs/00-gestion/sprint-01.md)
- [Cambio OpenSpec del primer sprint](openspec/changes/sprint-01-base-plazas-rag/proposal.md)
- [Reglas comunes para agentes](AGENTS.md)

Código objetivo: `tecnologia/backend/`, `tecnologia/app/`, `tecnologia/infra/`
y el módulo `tecnologia/rag/`. Documentación en `docs/`; especificaciones y cambios
en `openspec/`. Las integraciones de Codex/Antigravity, Claude Code y OpenCode
mantienen sus rutas estándar y usan la misma planificación.

CLI acordada: OpenSpec 1.14.1, Node >=20.19.0. Para empezar usa la guía de S1;
no reinicialices OpenSpec ni fusiones automáticamente la antigua propuesta
`feat/bootstrap-willakuy`, que contiene otro alcance y otros roles.
