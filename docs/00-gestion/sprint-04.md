# Sprint 4 — asistente de plazas con SQL

Planificación abierta por solicitud de Williams. El equipo puede comenzar las
tareas independientes desde `main` (`6d6c4a2`). Fechas y disponibilidad se
confirman con el equipo. Cambio OpenSpec
[`sprint-04-asistente-plazas-sql`](../../openspec/changes/sprint-04-asistente-plazas-sql/proposal.md).

## Objetivo

Permitir que una persona use el asistente Flutter para hacer consultas acotadas
sobre plazas y ver datos de PostgreSQL con su fuente. La herramienta SQL v1 ya
está integrada. El Sprint 4 conectará el intérprete, el POST del asistente y el
recorrido web. Se demostrará con datos sintéticos y PostgreSQL real.

## Reparto y dependencias

| Integrante | Entrega y horas estimadas | Puede empezar con | Necesita para cerrar su entrega |
|---|---|---|---|
| Henry | Intérprete y servicio sobre SQL v1 · 4 h | Herramienta y fixtures de main | Contrato J1 para comprobar integración |
| Juanjo | Contrato OpenAPI y ruta HTTP · 4 h | Contrato SQL interno y API actual | Servicio de Henry para integrar J2 |
| Williams | Pantalla Flutter, consumo HTTP y reintento · 4 h | Diseño de contrato y dobles para la pantalla | J1 para consumo HTTP y J2 para el recorrido real |
| Jhonathan | Preparación de entorno y aceptación real · 4 h | PostgreSQL y fixtures de main | J2, Flutter integrado y casos de Elio |
| Elio | Casos, trazabilidad y coordinación de revisión · 4 h | Fixtures sintéticas y contrato SQL | Resultados por autor y aceptación de Jhonathan |

Referencia de 6 h por persona, con 4 h de entrega, 1 h de coordinación/revisión y
1 h de reserva. El equipo puede usar parte de esa reserva para resolver el 504 de
S3 o reajustar la carga si requiere más tiempo. Cada integrante abre una rama
corta por tarea y entrega pruebas en su PR. Elio coordina el checklist.

## Demostración para cerrar S4

Desde Flutter, consultar plazas y ver su fuente, distinguir una consulta vacía
de una pregunta no soportada y reintentar tras un fallo recuperable. Conservar
la evidencia de PostgreSQL real y los resultados por caso. Cerrar tras revisión
conjunta e integración autorizada. LangGraph, WhatsApp, uso de modelos y
publicación del piloto quedan fuera de este incremento.

## Sprint 3 en paralelo

El [PR #31](https://github.com/WillimasRusbelths/WILLAKUY/pull/31) permanece en
borrador. En su [última ejecución de aceptación](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/43017599810)
la evaluación directa aprobó 11 casos y Flutter devolvió 504 en una consulta que
debía abstenerse. Jhonathan coordina I3 con Williams, Henry y Elio. El cierre
requiere verificar la abstención y la recuperación tras reiniciar Ollama.
El asistente SQL de S4 puede construirse y probarse con los servicios de main.

[Diseño](../../openspec/changes/sprint-04-asistente-plazas-sql/design.md) · [Tareas y criterios](../../openspec/changes/sprint-04-asistente-plazas-sql/tasks.md)
