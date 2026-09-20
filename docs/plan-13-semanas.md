# Plan de 13 semanas

## Capacidad y reglas de planificación

La capacidad nominal es 5 personas × 6 horas × 13 semanas = 390 horas-persona.
No son 390 horas de programación. La referencia semanal por persona es 3,5 horas
de implementación y pruebas, 1 hora de coordinación o revisión, 0,5 horas de
evidencia y 1 hora de reserva para aprendizaje e incidencias.

En todo el horizonte esto reserva aproximadamente 227,5 horas técnicas, 65 de
coordinación, 32,5 de evidencia y 65 de contingencia. Las horas reales se
registrarán; una visita larga desplaza otra actividad y la reserva no autoriza
funciones nuevas por adelantado. Codex tampoco elimina revisión ni pruebas.

R1–R13 cuentan desde el inicio de esta base. La equivalencia con semanas
académicas y las fechas calendario siguen pendientes de confirmación.

## Resultados semanales

| Semana | Resultado verificable | Criterio de cierre |
|---|---|---|
| R1 | Alcance piloto, contratos y bootstrap | Otro integrante levanta API, BD y cliente; supuestos visibles |
| R2 | Modelo, migraciones y autenticación administrativa | Migración limpia; acceso permitido y rechazado probado |
| R3 | Primer flujo vertical registro → publicación → consulta | Un registro persistido se publica y se consulta |
| R4 | Filtros, paginación, detalle y fechas | Vigencia, combinación de filtros y enlaces probados |
| R5 | Estados administrativos, auditoría y edición segura | Historial trazable, borradores protegidos y conflicto 409 |
| R6 | Núcleo completo con datos revisados | Demostración con DREA y decisión explícita sobre IA |
| R7 | Consulta natural convierte texto en filtros | Usa búsqueda existente y degrada sin bloquearla |
| R8 | Evaluación de IA y ensayo operativo | Métricas registradas y restauración de respaldo probada |
| R9 | Congelamiento funcional | IA aceptada o deshabilitada; a lo sumo una ampliación pequeña |
| R10 | Piloto con usuarios disponibles | Tareas, tiempos, resultados y observaciones registrados |
| R11 | Correcciones y segunda verificación | Cero defectos críticos abiertos |
| R12 | Manuales, capacitación y transferencia | Otra persona publica y restaura siguiendo la guía |
| R13 | Contingencia, informe y demostración | Versión, evidencia y limitaciones entregadas |

## Trabajo de R1: bootstrap

El cambio `bootstrap-willakuy` ocupa las 30 horas-persona de capacidad nominal de
una semana completa e incluye coordinación y revisión. Reuniones, coordinación o
incidencias pueden trasladar tareas sin añadir funciones ni ampliar el alcance.
Sus paquetes de trabajo son: confirmar
toolchains y estructura; crear API/configuración/health; preparar Compose y
Alembic; crear el cliente de conexión; añadir pruebas y CI; documentar y ejecutar
una reproducción cruzada. Las tareas OpenSpec las divide en bloques de 30–90
minutos y conserva tiempo para correcciones.

R1 no contiene tablas o pantallas de convocatorias, Firebase ni IA. Si el arranque
reproducible no cierra, esas funciones no se adelantan para aparentar progreso.

## Puertas de decisión

- Fin de R2: recalibrar capacidad con horas y dificultades reales.
- Fin de R3: debe existir un flujo vertical; si no, reducir interfaz y recuperar el
  núcleo.
- Fin de R6: si el núcleo no está estable, retirar semántica, APK e importador y
  renegociar la entrega IA.
- R9: congelar funciones. No usar R13 para iniciar una integración nueva.
- R10–R12: priorizar observación, corrección, operación y transferencia.

## Forma de trabajo y evidencia

Cada cambio OpenSpec tendrá una persona responsable, un revisor y una rama corta.
Migraciones, contratos y archivos compartidos se coordinan antes de integrar. Una
tarea termina cuando cumple su escenario, pasa pruebas relevantes, fue revisada,
puede demostrarse y conserva evidencia.

Por persona y semana se registrarán fecha, actividad, horas reales, resultado,
enlace a issue/PR/spec/prueba y validación requerida. Reuniones, visitas, pruebas y
desarrollo se anotan por separado; un commit no demuestra seis horas.

La asignación inicial propuesta es: Williams, alcance y coordinación; Henry,
entorno/CI/operación; Juanjo, modelo y API; Jhonathan, datos/búsqueda/evaluación;
Elio, Flutter. Es una propuesta organizativa que el equipo puede ajustar sin
cambiar los contratos del producto.
