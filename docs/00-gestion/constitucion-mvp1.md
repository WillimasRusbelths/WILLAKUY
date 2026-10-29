# Constitución técnica de trabajo — MVP1 con RAG

## Estado y procedencia

Base operativa preparada a partir del DEDS v0.1 y de las decisiones expresas del
usuario: RAG pertenece al MVP1. Los roles se toman del DEDS.
Esta base no acredita firma del equipo, aprobación del tutor o aprobación de DREA,
ni reemplaza una constitución institucional que exista fuera del repositorio.
La incorporación de esa constitución y reconciliación con Overleaf quedan
pendientes para una tarea documental posterior, sin bloquear implementación.

## Producto y decisiones vigentes

- Consulta de plazas de trabajo y prácticas del piloto, con fuente oficial y vigencia.
- Asistente que interpreta preguntas y utiliza registros reales del servicio de plazas.
- RAG sobre un corpus acotado y verificado, con respuestas respaldadas por citas.
- Un monolito modular, un backend y PostgreSQL; clientes Flutter y adaptadores externos.
- Un sprint compartido con objetivo de equipo y tareas individuales. Fechas concretas
  se acuerdan al planificar; no se copian automáticamente las del DEDS anterior.
- Capacidad de referencia: 5 × 6 h = 30 h semanales.
  Son horas totales de equipo, no exclusivamente programación. Cada persona confirma
  sus horas disponibles en planificación.

## Responsabilidades

| Integrante | Responsabilidad | Coordinación durante la semana |
|---|---|---|
| Elio (E5) | Producto, requisitos, corpus y evaluación | Casos con Henry; aceptación y UX con Williams |
| Juanjo / Juan Josué (E3) | Arquitectura, backend, SQL y contratos | Contratos con consumidores; integración con Henry y Jhonathan |
| Henry (E2) | Motor RAG y diseño interno | Preparación del motor con Juanjo; evaluación con Elio |
| Williams (E1) | UX y Flutter web/Android | Consumo HTTP con Juanjo; recorridos con Elio |
| Jhonathan (E4; Jonathan en registros anteriores) | Infraestructura, ejecución, CI y operación | Entorno con Juanjo; aceptación con todos |

Acuerdo vigente del usuario para S2: cada integrante implementa, prueba y documenta
su trabajo; la revisión conjunta se hace al cierre semanal con apoyo de Codex.
No se asignan revisores individuales obligatorios por tarea. La coordinación de
contratos con Juanjo y sus consumidores continúa durante la semana y no equivale
a una aprobación formal. Juanjo coordina arquitectura y contratos; Elio coordina
alcance y consulta a la contraparte cuando afecte compromisos institucionales.
Las reglas de protección de GitHub siguen aplicando; no se inventan revisiones ni firmas.

Para S3, Williams solicitó continuar el mismo flujo y autorizó crear e integrar
la planificación. Se mantiene entrega individual con pruebas/documentación y
revisión conjunta con apoyo de Codex; fechas y disponibilidad siguen pendientes
de confirmación. El reparto concreto está en [sprint-03.md](sprint-03.md).

## Reglas del sprint

1. Un objetivo de equipo y un backlog de sprint, con tareas individuales y dependencias.
2. Planificación conjunta de 20 minutos; breve actualización asincrónica de avance,
   siguiente paso y bloqueo durante la semana; demostración y retrospectiva al cierre.
3. Referencia por persona: 4 h de entrega con pruebas y documentación, 1 h de
   coordinación/revisión y 1 h de reserva. Ajustar a disponibilidad real, sin horas ficticias.
4. Ramas cortas por tarea, preferiblemente hasta tres días; dividir tareas mayores.
   Las cinco ramas iniciales son ramas de la primera tarea, no ramas permanentes de persona.
5. Cada integrante entrega resultados y evidencia en su PR. Elio coordina la
   actualización del `tasks.md` compartido y del estado del sprint, contrastando
   esa evidencia. Los autores no editan simultáneamente ese checklist desde sus
   ramas; canalizan sus resultados a Elio para la actualización coordinada.

## Definición de Listo

Una tarea entra en el sprint cuando tiene valor y criterio comprobable, responsable
único, rutas previstas, estimación, tamaño pequeño y dependencias identificadas. Si depende de una credencial,
documento o decisión no disponible, separar el trabajo independiente del bloqueado.

## Definición de Terminado

- Cumple los escenarios acordados con evidencia y pruebas de la lógica incorporada.
- Revisión conjunta semanal registrada y PR integrado con autorización;
  comprobaciones aplicables en verde, sin secretos ni aprobaciones atribuidas.
- Contrato compatible o modificación acordada con sus consumidores.
- Documentación, decisiones y trazabilidad actualizadas.
- Otro integrante puede reproducir el resultado; se demuestra al cierre del sprint.
- No se marca terminado por generar código, abrir un PR, crear artefactos o simular datos reales.

## Cambios y conflictos

Elio registra motivo, impacto, responsable y decisión; Juan y los consumidores
revisan impacto técnico. Cambios institucionales requieren validar el acuerdo externo.
Un cambio de alcance modifica el backlog y la capacidad, no solo el prompt del agente.

| ID local | Decisión | Procedencia | Acción pendiente |
|---|---|---|---|
| DEC-001 | Incluir RAG en MVP1 | Confirmación del usuario en este chat | Actualizar exclusiones y capítulos afectados del DEDS |
| DEC-002 | Trabajar con un sprint compartido y tareas individuales | Organización acordada para el equipo | Fijar fechas y disponibilidad al iniciar S1 |
| DEC-003 | Mantener roles del DEDS | Base de planificación actual | Revisión conjunta del equipo en S1 |
| DEC-004 | Corpus inicial de PDFs con texto y pgvector en PostgreSQL | Propuesta técnica acotada | Validar corpus oficial antes del piloto; Henry/Juan comprueban modelo y compatibilidad |
| DEC-005 | Elio desarrolla evaluación RAG; construcción paralela con contratos/fixtures | Solicitud del usuario | Revisión de consumidores del contrato; aceptación integrada con servicios reales |

Los IDs son registros locales, no tickets creados en Jira. La rama anterior
`feat/bootstrap-willakuy` se conserva como referencia histórica y no se fusiona
completa porque propone otro alcance y distribución de roles.
