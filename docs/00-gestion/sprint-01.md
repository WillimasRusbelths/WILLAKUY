# Sprint 01 — plazas y recuperación RAG

Estado: **cerrado técnicamente, 25/25 tareas**, con implementación y pruebas
integradas en `main`. [Acta y evidencia](cierre-s1.md).

## Objetivo entregado

Desde un clon limpio, instalar API, PostgreSQL y Flutter, consultar una plaza
importada y recuperar un fragmento PDF con página y fuente mediante embeddings
reales. La UI presenta evidencia recuperada; la generación sigue dentro del
MVP1 y requiere un cambio nuevo con evaluación propia.

## Entregas y ramas históricas

| Integrante | Entrega integrada | Rama S1 cerrada |
|---|---|---|
| Elio | 18 casos, evaluador y reportes reales cargado/vacío | `test/s1-evaluacion-rag` |
| Juan Josué | Contratos, backend, plazas SQL, ingesta CSV y adaptador RAG | `feat/s1-api-plazas` |
| Jonathan | Entorno Compose, CI y reproducción | `chore/s1-entorno-ci` |
| Henry | PDF por página, chunks, E5 real, citas y pgvector | `feat/s1-rag-pdf` |
| Williams | Flutter: plazas/filtro/detalle y evidencia documental | `feat/s1-flutter-consulta` |

El usuario delegó a Codex completar pendientes, revisar e integrar el sprint.
Los autores originales y sus commits se conservan; el acta identifica esa
asistencia sin atribuir revisiones humanas a los integrantes.

## Reproducción y metodología

Seguir [arranque-s1.md](arranque-s1.md), con un lockfile Python y versiones
fijadas. [La revisión técnica](revision-tecnica-s1.md) registra la compatibilidad
de contratos, migraciones, evaluación y cliente.

Las especificaciones consolidadas están en `openspec/specs/`. El checklist,
propuesta, diseño y deltas de este sprint están en
`openspec/changes/archive/2026-10-19-sprint-01-base-plazas-rag/`.
El archivo conserva la planificación y sus evidencias; no es un lugar de trabajo
para el siguiente incremento.

## Cómo seguir trabajando

Cada integrante actualiza su clon desde `main` y crea una rama corta para una
tarea nueva. El equipo comparte objetivo y sprint; no hay un sprint independiente
por integrante ni ramas permanentes de persona.

```bash
git switch main
git pull --ff-only
git switch -c feat/nombre-de-la-tarea
```

Leer AGENTS.md, constitución y contratos, proponer el cambio OpenSpec, implementar
con pruebas y revisar mediante PR antes de integrar. Usar contratos y dobles solo
en tests para construir en paralelo; la aceptación del sistema exige servicios
reales. [El backlog candidato](siguiente-sprint.md) no inicia implementación ni
compromete capacidad humana sin planificación.

Overleaf, corpus oficial autorizado y validación institucional siguen fuera del
cierre técnico de S1. Los resultados publicados usan muestras sintéticas.
