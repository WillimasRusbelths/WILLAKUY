# Base para planificar el siguiente sprint

S2 está [cerrado técnicamente](cierre-s2.md): arranque documental, interacción Flutter,
evaluación y aceptación con fallos verificadas. El [plan de S2](sprint-02.md)
se conserva como referencia de alcance y estimaciones. Se puede planificar S3
sobre main actualizado, con nuevo objetivo, tareas y capacidad acordados.
El backlog siguiente conserva candidatos; no se da por implementado ni se inicia
S3 automáticamente por cerrar S2.

S1 deja funcionando los dos recorridos, contratos compartidos, corpus versionado,
evaluador, CI y arranque reproducible. La generación de respuestas sigue dentro
del MVP1 y será un cambio nuevo, especificado antes de implementarlo.

Después de S1, el [PR #9](https://github.com/WillimasRusbelths/WILLAKUY/pull/9)
integró la herramienta interna SQL, cerrada documentalmente el 2026-10-21.
Su [especificación vigente](../../openspec/specs/consulta-sql-asistente/spec.md)
y [evidencia](evidencia-herramienta-sql-juan.md) delimitan lo entregado; la conexión
al grafo y los controles de acceso del futuro canal siguen pendientes.

## Capacidad y evidencia disponibles

- Se comprobaron 123 pruebas Python y 19 Flutter; la suite de Python con modelo
  real tarda aproximadamente 13–16 segundos en el entorno cloud comprobado.
- El build web observado tarda aproximadamente 30 segundos; la primera CI
  completa aprobada tardó 7 minutos por descarga de herramientas y artefactos.
- Estos tiempos son de herramientas, no horas trabajadas por los integrantes.
  No hay un registro fiable de dedicación humana que permita asignar velocidad
  individual. Confirmar disponibilidad real al planificar; la referencia de la
  constitución sigue siendo 5 × 6 h, incluyendo coordinación y pruebas.
- En este cierre el usuario delegó ejecución y revisión técnica a Codex. No se
  atribuye a cada integrante el tiempo de esa asistencia ni firmas de aprobación.

## Backlog candidato, por priorizar

| Trabajo candidato | Responsable de referencia | Criterio para planificar |
|---|---|---|
| Especificar respuesta generada, citas y abstención; validar un flujo acotado | Henry con Juan | Contrato de salida, fuentes permitidas y comportamiento sin evidencia antes de implementar |
| Ampliar corpus autorizado y evaluación de respuestas respaldadas | Elio con Henry | Muestras autorizadas, casos negativos, revisión de citas y métricas separadas de recuperación |
| Conectar el asistente a la herramienta SQL ya integrada | Henry con Juan | Consumir el contrato interno existente; especificar acceso del canal, interpretación y traducción de errores antes de implementar |
| Presentar respuesta y citas verificables en Flutter | Williams con Elio | UX revisada contra el contrato nuevo, estados de error y trazabilidad de documento/versión |
| Preparar operación del piloto, respaldo/restauración y entorno objetivo | Jonathan con Juan | Destino y acceso acordados; reproducción y restauración comprobables |

Android y WhatsApp conservan su prioridad propuesta, pendiente de revisión del
equipo; no se eliminan del alcance por este cierre. Corpus oficial, actualización
de Overleaf y validación institucional siguen fuera de la aceptación sintética S1.

## Cómo comenzar otra tarea

Actualizar `main`, proponer un cambio OpenSpec con alcance comprobable y crear
una rama corta por tarea. Las ramas iniciales de S1 ya se cerraron; no son ramas
permanentes de cada integrante. No se han creado ramas ni implementado funciones
del siguiente sprint durante este cierre.

```bash
git switch main
git pull --ff-only
git switch -c feat/nombre-de-la-tarea
```
