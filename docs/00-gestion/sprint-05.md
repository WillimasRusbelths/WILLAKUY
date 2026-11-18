# Sprint 5 — corpus documental y fuentes

**Cerrado técnicamente el 18 de noviembre de 2026.** [Acta y evidencia](cierre-s5.md).

El equipo abre S5 en paralelo con la revisión del Sprint 4. El objetivo
propuesto es que la búsqueda documental de WILLAKUY recupere evidencia de
varios PDF, distinga versiones activas y muestre la fuente correcta en Flutter.
El cambio parte de `main` y del GET documental ya disponible.

## Reparto

| Integrante | Entrega | Dependencia para la aceptación |
|---|---|---|
| Henry | Verificación de recuperación, versiones y aislamiento con E5 | Casos de Elio e inventario validado |
| Juanjo | Inventario, validación e ingesta reproducible con el CLI | Datos sintéticos de Elio para validar el lote |
| Williams | Identidad, versión y enlace de los fragmentos en Flutter | Puede empezar con el contrato vigente. Prueba real con el lote |
| Jhonathan | Entorno aislado y recorrido integrado | CLI, E5, Flutter y casos preparados |
| Elio | PDF sintéticos, evaluación y revisión de evidencias | Resultados de Henry y Jhonathan para el contraste |

Se estiman hasta 6 h por persona con coordinación y reserva. Las fechas y
disponibilidad se acuerdan con el equipo. La prueba se puede completar con
muestras sintéticas. Incorporar documentos institucionales requiere permiso.

## Revisión del Sprint 4 en paralelo

Cada integrante revisa la evidencia de su parte en la
[matriz del PR #39](https://github.com/WillimasRusbelths/WILLAKUY/blob/3e5a779159d2b641a999102196e479dd7c70e2ac/docs/01-analisis-de-sistema/04-asistente-plazas.md).
Elio reúne observaciones y registra la decisión del equipo en EL2 del S4.
La revisión no condiciona el inicio de las tareas documentales de S5.

## Criterio de cierre del Sprint 5

Demostrar desde Flutter resultados de varios PDF con su fuente, comprobar
que solo se recuperan versiones activas del corpus configurado y conservar
evidencia de E5 y PostgreSQL reales. Revisar los resultados con el equipo.
El alcance mantiene el Sprint 9 para pruebas finales y demostración.

[Propuesta](../../openspec/changes/archive/2026-11-18-sprint-05-corpus-documental/proposal.md) ·
[Diseño](../../openspec/changes/archive/2026-11-18-sprint-05-corpus-documental/design.md) · [Tareas y dependencias](../../openspec/changes/archive/2026-11-18-sprint-05-corpus-documental/tasks.md)
