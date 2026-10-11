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

| Integrante | Responsabilidad | Revisión y colaboración |
|---|---|---|
| Elio | Producto y requisitos; en S1 casos y evaluador RAG | Revisa aceptación y UX; Henry mantiene trazabilidad con su revisión |
| Juan Josué | Arquitectura, backend, SQL, importación y contratos | Revisa integración técnica; Williams revisa contrato y Henry su backend |
| Henry | Asistente, RAG, evaluación y coordinación de calidad | Juan revisa integración y código RAG; Henry respalda infraestructura |
| Williams | UX y Flutter web/Android | Elio revisa UX; Juan revisa contratos y conexión con API |
| Jonathan | Scrum, entorno, CI, despliegue, respaldos y WhatsApp | Juan revisa infraestructura; Henry prueba reproducción |

Todos implementan pruebas y documentan su entrega. El autor no aprueba su propio PR.
Los cambios de contrato necesitan acuerdo de Juan y Williams; si uno es autor,
el otro revisa. Arquitectura se coordina con Juan y requiere revisión de otro integrante
cuando él sea el autor. Elio coordina cambios de alcance y consulta a la contraparte
cuando afecten compromisos institucionales.

## Reglas del sprint

1. Un objetivo de equipo y un backlog de sprint, con tareas individuales y dependencias.
2. Planificación conjunta de 20 minutos; breve actualización asincrónica de avance,
   siguiente paso y bloqueo durante la semana; demostración y retrospectiva al cierre.
3. Referencia por persona: 4 h de entrega con pruebas y documentación, 1 h de
   coordinación/revisión y 1 h de reserva. Ajustar a disponibilidad real, sin horas ficticias.
4. Ramas cortas por tarea, preferiblemente hasta tres días; dividir tareas mayores.
   Las cinco ramas iniciales son ramas de la primera tarea, no ramas permanentes de persona.
5. Un responsable del cambio OpenSpec coordina los artefactos compartidos. Cada autor
   modifica solo sus tareas y adjunta evidencia en el PR.

## Definición de Listo

Una tarea entra en el sprint cuando tiene valor y criterio comprobable, responsable,
revisor, tamaño pequeño y dependencias identificadas. Si depende de una credencial,
documento o decisión no disponible, separar el trabajo independiente del bloqueado.

## Definición de Terminado

- Cumple los escenarios acordados con evidencia y pruebas de la lógica incorporada.
- PR revisado e integrado; comprobaciones aplicables en verde, sin secretos.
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
