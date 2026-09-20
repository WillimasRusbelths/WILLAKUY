# Supuestos y pendientes

Los siguientes puntos no bloquean la especificación ni la implementación del
bootstrap. Sí deben resolverse antes del cambio o hito indicado; mientras tanto
no se presentarán como compromisos institucionales.

| Tema | Supuesto de trabajo reversible | Responsable propuesto / evidencia | Límite temporal |
|---|---|---|---|
| Instituciones y tipos del piloto | DREA y como máximo una UGEL; `TRABAJO` y `PRACTICA` | Williams con DREA / acta o registro | Antes de cerrar R1 |
| Fuentes y operador | Un integrante puede operar inicialmente; no se asume API ni operador DREA | Williams y Juanjo / lista de fuentes y rutina | Antes del flujo de publicación |
| Muestra y fechas | Revisar 20–30 casos, incluidas ampliaciones y cancelaciones | Juanjo y Jhonathan / matriz contrastada | Antes de fijar reglas de dominio |
| Periodos por puesto | El plazo se comparte por convocatoria hasta que la muestra demuestre lo contrario | Equipo de datos / ejemplos oficiales | Antes del modelo definitivo |
| Frecuencia de actualización | Revisión cada día hábil como propuesta, no como SLA | Oficina responsable / acuerdo operativo | Antes del piloto |
| Hosting y custodio | No existe infraestructura comprometida; 2 vCPU, 4 GB RAM y 40 GB son solo punto de medición | Henry y Williams / alternativas y presupuesto | R1–R2; ensayo en R8 |
| Android, WhatsApp e IA | No son obligaciones confirmadas; si alguna lo fuera, se intercambia alcance | Williams con tutor / alcance académico confirmado | Antes de R2 |
| Proveedor y gasto LLM | Ninguno seleccionado; búsqueda funciona sin credencial | Responsable técnico / prueba de costo y calidad | Después de R6 |
| Usuarios e instrumento del piloto | 5–10 usuarios disponibles y cinco tareas equivalentes son una propuesta | Tutor/DREA / participantes e instrumento | Antes de R10 |
| Respaldo y soporte | RPO 24 h, RTO 4 h de atención y siete copias son objetivos a probar, no SLA | Custodio por definir / restauración medida | Antes de transferencia |
| Calendario académico | R1–R13 comienza ahora; falta mapear fechas y semanas S4–S16 | Williams / cronograma aprobado | En R1 |
| Roles del equipo | La distribución del plan es propuesta, no reasignación confirmada | Equipo / acuerdo de trabajo | En R1 |

## Decisiones que sí están fijadas técnicamente

- Monolito modular con una API y un PostgreSQL.
- Flutter web como canal comprometido primero.
- Carga manual con verificación y fuente oficial.
- Firebase solo para identidad administrativa en un cambio posterior.
- Ninguna automatización o IA forma parte de `bootstrap-willakuy`.

## Contradicciones o precisiones encontradas

El README original describía una “centralización ... de la DREA y UGEL” sin
delimitar cobertura. Esa frase podía interpretarse como todas las UGEL; se precisó
como piloto de instituciones acordadas. No había specs ni cambios existentes que
contradijeran la base, y el documento base era el único archivo no versionado al
iniciar esta preparación.

La fecha exacta del comienzo y la equivalencia entre R1–R13 y el calendario
universitario aún no están confirmadas. Esto no afecta las interfaces del
bootstrap; sí afecta fichas, hitos y evidencia, por lo que no se inventarán fechas.
Además, la base está rotulada 20/09/2026 mientras que el entorno local que creó el
cambio OpenSpec reportó 19/09/2026; se conserva la fecha automática del CLI y se
deja el calendario académico pendiente de confirmación.
