# Base para planificar el siguiente sprint

S2 está [cerrado técnicamente](cierre-s2.md): arranque documental, interacción Flutter,
evaluación y aceptación con fallos verificadas. El [plan de S2](sprint-02.md)
se conserva como referencia de alcance y estimaciones. S3 ya tiene [planificación](sprint-03.md) autorizada para integrar: respuesta
con citas y abstención, 15 tareas pendientes y 30 h de referencia del equipo.
Su creación no entrega generación. El backlog siguiente conserva los candidatos
restantes y se vuelve a priorizar antes de incorporarlos.

S1 deja funcionando los dos recorridos, contratos compartidos, corpus versionado,
evaluador, CI y arranque reproducible. La generación de respuestas sigue dentro
del MVP1 y será un cambio nuevo, especificado antes de implementarlo.

Después de S1, el [PR #9](https://github.com/WillimasRusbelths/WILLAKUY/pull/9)
integró la herramienta interna SQL, cerrada documentalmente el 2026-10-21.
Su [especificación vigente](../../openspec/specs/consulta-sql-asistente/spec.md)
y [evidencia](evidencia-herramienta-sql-juan.md) delimitan lo entregado; la conexión
al grafo y los controles de acceso del futuro canal siguen pendientes.

## Capacidad y evidencia disponibles

- Base S2: 285 pruebas Python, 55 subcasos y 32 Flutter; aceptación real aprobada.
  El [acta S2](cierre-s2.md) conserva los resultados, hashes y sus límites.
- Estos resultados corresponden a recuperación y estabilidad; no miden generación.
  La aceptación S3 requiere LLM real además de los servicios existentes.
- Referencia de S3: cinco integrantes × seis horas, con cuatro de entrega, una de
  coordinación y una de reserva por persona. Confirmar fechas/disponibilidad;
  no se infieren horas humanas desde tiempos de herramientas.
- Cada responsable implementa, prueba y documenta; Elio desarrolla además casos y
  evaluador y coordina estado contrastando la evidencia. No se inventan firmas.

## Backlog candidato, por priorizar

| Trabajo candidato | Responsable de referencia | Criterio para planificar |
|---|---|---|
| Respuesta generada, citas y abstención | Henry con Juan | Incluida en el plan S3; contratos y ejecución real todavía pendientes |
| Ampliar corpus autorizado y evaluación de respuestas respaldadas | Elio con Henry | Muestras autorizadas, casos negativos, revisión de citas y métricas separadas de recuperación |
| Conectar el asistente a la herramienta SQL ya integrada | Henry con Juan | Consumir el contrato interno existente; especificar acceso del canal, interpretación y traducción de errores antes de implementar |
| Respuesta y citas en Flutter | Williams con Elio | Incluida en S3; conservar recuperación y probar el contrato nuevo |
| Preparar operación del piloto, respaldo/restauración y entorno objetivo | Jonathan con Juan | Destino y acceso acordados; reproducción y restauración comprobables |

Android y WhatsApp conservan su prioridad propuesta, pendiente de revisión del
equipo; no se eliminan del alcance por este cierre. Corpus oficial, actualización
de Overleaf y validación institucional siguen fuera de la aceptación sintética S1.

## Cómo comenzar otra tarea

Actualizar `main`, proponer un cambio OpenSpec con alcance comprobable y crear
una rama corta por tarea. Las ramas iniciales de S1 ya se cerraron; no son ramas
permanentes de cada integrante. La planificación S3 tiene su rama documental/PR; las ramas de implementación
se crean después desde main actualizado, sin dar funciones por entregadas.

```bash
git switch main
git pull --ff-only
git switch -c feat/nombre-de-la-tarea
```
