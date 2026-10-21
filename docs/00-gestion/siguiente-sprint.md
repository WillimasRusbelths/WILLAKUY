# Base para planificar el siguiente sprint

S1 deja funcionando los dos recorridos, contratos compartidos, corpus versionado,
evaluador, CI y arranque reproducible. La generación de respuestas sigue dentro
del MVP1 y será un cambio nuevo, especificado antes de implementarlo.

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
| Preparar controles de operación e integración del asistente con SQL | Juan | Las plazas y vigencia continúan saliendo de SQL; decisiones de acceso y errores explícitas |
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
