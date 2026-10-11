# Plan de nueve semanas

Nueve sprints semanales compartidos desde la fecha de inicio que acuerde el equipo.
Este plan reemplaza el horizonte técnico de trece semanas de la propuesta anterior.
Las estimaciones no acreditan avance; al cierre se registra lo demostrado y lo pendiente.

| Sprint | Objetivo de equipo | Evidencia de salida |
|---|---|---|
| S1 | Base reproducible y primer recorrido de plazas + recuperación documental | Un compañero levanta el sistema; consulta una plaza y recupera un fragmento de un PDF con página y fuente. Todavía no es generación RAG completa |
| S2 | Ingesta usable y recuperación evaluada con muestras oficiales | Cuadro validado con reporte y deduplicación; PDFs identificados/versionados; pruebas de recuperación y línea base con preguntas de referencia |
| S3 | Primera respuesta RAG completa y asistente acotado | Pregunta → recuperación → respuesta con citas; abstención y fallos verificados; filtros del asistente producen plazas SQL reales |
| S4 | Integración de UX y decisiones de capacidad | Web de plazas y documentos integrada; versiones/fechas y errores claros; Elio registra calendario y decisión explícita de Android, WhatsApp, refinamiento y caché |
| S5 | Canales y seguridad según prioridades confirmadas | Pruebas de sesión, límites y saneamiento; Android/WhatsApp conforme a la decisión S4; evaluación conjunta SQL/RAG y datos reales autorizados |
| S6 | Versión candidata de funcionalidades y ensayo de operación | Recorrido extremo a extremo, evaluaciones, pruebas de carga, despliegue y restauración; no se añaden nuevas funciones después sin decisión explícita |
| S7 | Piloto acotado | Usuarios ejecutan tareas; errores, tiempos, citas, costos y aceptación registrados; no se presenta una demo sintética como validación institucional |
| S8 | Correcciones, manuales y transferencia | Defectos críticos resueltos; otro operador reproduce carga, consulta y restauración con la guía |
| S9 | Reserva, entrega y demostración final | Versión identificada, evidencia, limitaciones, informe y accesos transferidos; espacio para incidencias, sin nuevas integraciones |

## Capacidad y decisiones

Referencia: 30 h totales por semana y 270 h en nueve semanas. Confirmar horas reales
en S1. Coordinación, aprendizaje, revisión y pruebas consumen esa capacidad.
No añadir RAG encima del calendario anterior sin reestimar.

Revisión de capacidad al terminar S1 y S3, y semanal después. Recuperar primero
integración y calidad: reducir pulido visual o dividir entregas; registrar cualquier
cambio de alcance con Elio. RAG, fuentes comprobables y pruebas no se sustituyen por
una demo con respuestas fijas. Si una dependencia externa impide entregar, indicar
qué flujo funciona y cuál está bloqueado.

El equipo usa un backlog común. Antes del siguiente sprint prepara solo las tareas
con dependencias disponibles. Elio prioriza, Jonathan coordina el seguimiento,
Juan coordina contratos y arquitectura y cada integrante estima su propia entrega.

## Estado real al preparar esta base

main contiene herramientas y carpetas; no hay aplicación, contrato OpenAPI,
dependencias de producto, base de datos ni CI implementados. Esta entrega agrega
planificación y reglas, no acredita que las salidas de S1 ya estén realizadas.
S1 se detalla en `sprint-01.md` y en el cambio OpenSpec `sprint-01-base-plazas-rag`.
