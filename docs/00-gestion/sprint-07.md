# Sprint 7 — ensayo del piloto interno

Partimos de [Sprint 6 cerrado](cierre-s6.md) y de `main` en `00cb3cb`.
El objetivo es reproducir desde un clon limpio un entorno interno donde una
persona del equipo pueda consultar plazas y abrir fuentes documentales en
Flutter web. El ensayo utiliza Docker Compose, FastAPI, PostgreSQL/pgvector,
E5 y datos sintéticos. Se ejecuta en loopback, en un proyecto Compose aislado
de otros entornos.

## Tareas por integrante

| Integrante | Primera tarea que puede comenzar | Segunda tarea y dependencias |
| --- | --- | --- |
| Williams | W1. Documentar cómo compilar Flutter para el origen del ensayo y verificar la navegación web. | W2. Adaptar la verificación de navegador para plaza y enlace documental. Usa los casos de EL1 y los orígenes de I1. |
| Henry | H1. Definir y comprobar el perfil E5 del ensayo, con el modelo fijado y montado en solo lectura. | H2. Verificar en la API Compose la recuperación con procedencia y exclusiones. Usa los casos de EL1 y la configuración de I1. |
| Juanjo | J1. Preparar el diagnóstico HTTP de salud, disponibilidad documental y orígenes CORS. | J2. Preparar el sembrado reproducible de plazas sintéticas con el importador vigente. Usa los casos de EL1. |
| Jhonathan | I1. Preparar el arranque y la parada del ensayo con Compose, configuración de ejemplo y recursos aislados. | I2. Ejecutar el ensayo desde un clon limpio y publicar el reporte integrado. Usa W2, H2, J1, J2 y EL1. |
| Elio | EL1. Versionar la matriz de aceptación sintética y los resultados esperados. | EL2. Contrastar el reporte integrado y registrar la decisión de cierre con el equipo. Depende de I2. |

Cada integrante tiene **4 h estimadas de entrega** (dos tareas de 2 h), 1 h
para coordinación y revisión y 1 h de reserva. El equipo acuerda fechas y
disponibilidad. Cada persona abre su rama de trabajo desde `main` actualizado,
publica la evidencia de su tarea en un PR y coordina el checklist con Elio.
Los [identificadores, ramas sugeridas, rutas y criterios](../../openspec/changes/sprint-07-ensayo-piloto-interno/tasks.md)
figuran en OpenSpec.

## Aceptación del sprint

1. Levantar PostgreSQL, aplicar las migraciones, cargar las fixtures y abrir
   Flutter web en el entorno aislado.
2. Verificar salud SQL y disponibilidad documental por separado. Consultar
   `DEMO-001`, abrir la fuente de la plaza y la página de la versión activa
   esperada del documento. Comprobar por API la exclusión de la versión
   anterior y del corpus auxiliar.
3. Con un manifiesto E5 inválido de prueba, comprobar que la búsqueda
   documental informa indisponibilidad y las plazas siguen operativas. Al
   restaurar el manifiesto válido y reiniciar la API, repetir la búsqueda.
4. Registrar commit, versiones, estados HTTP y capturas. Elio contrasta el
   reporte con la matriz y recoge la decisión del equipo.

## Sprints restantes

- **Sprint 7.** Ensayo interno con datos sintéticos.
- **Sprint 8 (propuesto).** Preparar el piloto en el entorno objetivo y su
  guía operativa. Confirmar acceso, condiciones de despliegue y muestras
  autorizadas con la DREA. Revisar el estado de S3 y S4 antes de fijar qué
  funciones entran al piloto.
- **Sprint 9.** Pruebas finales, demostración y cierre del proyecto.

El [PR #31](https://github.com/WillimasRusbelths/WILLAKUY/pull/31) conserva el seguimiento de
la aceptación generativa de S3. El [PR #39](https://github.com/WillimasRusbelths/WILLAKUY/pull/39)
conserva el seguimiento de la integración del asistente de plazas de S4.
El ensayo del Sprint 7 usa las funciones disponibles en `main`. El
despliegue institucional y el uso de documentos de la DREA dependen de los
acuerdos para el piloto.

[Propuesta](../../openspec/changes/sprint-07-ensayo-piloto-interno/proposal.md) · [Diseño](../../openspec/changes/sprint-07-ensayo-piloto-interno/design.md)
