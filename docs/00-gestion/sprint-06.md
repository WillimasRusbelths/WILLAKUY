# Sprint 6 — respaldo y restauración para el piloto

Partimos de [Sprint 5 cerrado](cierre-s5.md) y de `main` en `fa7b692`.
El objetivo es respaldar los datos de WILLAKUY, restaurarlos en una base aislada
y comprobar desde Flutter que se recuperan las mismas plazas y fuentes documentales.
El ensayo usa PostgreSQL con pgvector, el modelo E5 ya fijado y datos sintéticos.

## Reparto

| Integrante | Entrega | Puede empezar con | Dependencia para terminar |
| --- | --- | --- | --- |
| Williams | W1 guía breve de comprobación en Flutter. W2 prueba en navegador de una plaza y una fuente restauradas. | Pantallas y contratos de `main` | EL1 fija los casos. I1 entrega la base restaurada para ejecutar W2 en I2. |
| Henry | H1 prueba de recuperación y procedencia documental. H2 compara antes y después e incluye versión anterior y corpus auxiliar. | Inventarios y casos sintéticos de S5 | EL1 confirma los casos. I1 aporta el entorno para la comparación real en I2. |
| Juanjo | J1 comprobación de esquema, migración y pgvector. J2 comprueba plazas por API y el rechazo de bases incompatibles. | API, Alembic y fixtures de `main` | EL1 confirma la plaza y los campos esperados. I1 aporta las dos bases para I2. |
| Jhonathan | I1 implementa respaldo y restauración en una base nueva. I2 ejecuta y reúne el recorrido con servicios reales. | PostgreSQL, Compose y utilidades de prueba de `main` | I2 consume las comprobaciones J2, H2 y W2 sobre los casos EL1. |
| Elio | EL1 prepara matriz, datos esperados y criterios. EL2 contrasta los resultados y registra el cierre. | Corpus S5 y la fixture de plazas | EL2 necesita el reporte I2 y el resultado de la revisión. |

Cada integrante tiene **4 h estimadas de entrega**, 1 h para coordinación y
revisión, y 1 h de reserva. Las fechas y disponibilidad se acuerdan en equipo.
Abrir una rama corta desde la base de trabajo y registrar la evidencia en el PR
de cada entrega. Elio coordina la actualización del checklist.

## Demostración de cierre

1. Cargar plazas y documentos de prueba con la revisión documental activa.
2. Respaldar PostgreSQL y restaurar en una base nueva del entorno aislado.
3. Ejecutar la API y Flutter sobre la base restaurada. Verificar el detalle de
   una plaza y una fuente documental, incluida la versión y página.
4. Confirmar las exclusiones de la versión anterior y del corpus ajeno. Probar
   que un respaldo inválido o un destino ocupado se rechazan.
5. Registrar los resultados de la restauración, el tiempo observado y la
   revisión de la evidencia en EL2.

Los pendientes del [Sprint 3](https://github.com/WillimasRusbelths/WILLAKUY/pull/31)
y del [Sprint 4](https://github.com/WillimasRusbelths/WILLAKUY/pull/39) conservan
su seguimiento. El ensayo se puede completar sin proveedor generativo, documentos
institucionales ni acceso al entorno de la DREA. Este sprint prepara el
procedimiento para un piloto posterior. El **Sprint 9** se reserva para pruebas
finales y demostración.

[Propuesta](../../openspec/changes/archive/2026-11-19-sprint-06-respaldo-restauracion/proposal.md) ·
[Diseño](../../openspec/changes/archive/2026-11-19-sprint-06-respaldo-restauracion/design.md) ·
[Tareas y criterios](../../openspec/changes/archive/2026-11-19-sprint-06-respaldo-restauracion/tasks.md)

[Cierre técnico y evidencia](cierre-s6.md).
