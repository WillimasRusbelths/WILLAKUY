# Tasks

Cambio: `herramienta-sql-asistente`. Rama: `codex/herramienta-sql-asistente`.
Responsable: Juan Josué. Revisores: Henry (backend/consumidor) y
Jonathan (operación/runner). Juan comunicó su conformidad en el chat;
la procedencia y los límites del registro constan en la evidencia de entrega.
No hay IDs Jira, fechas de sprint ni horas humanas aprobadas asociadas a este plan.

El avance se registra en las casillas y su evidencia; la existencia de
propuesta/specs/diseño no acredita implementación. La conexión del grafo de Henry no es dependencia de construcción
ni de aceptación de esta herramienta. No editar S1 archivado ni tareas de otros.
Si el trabajo supera tres días, separar contrato/configuración y herramienta/
aceptación en PR pequeños sin declarar la capacidad completa antes de verificarla.

## 1. Contrato interno y configuración

- [x] 1.1 Definir modelos estrictos de solicitud y resultado, discriminados por operación y éxito/error; documentar el contrato en docs/api/asistente-sql-interface.md con ejemplos, límites y códigos de design.md. Responsable: Juan; revisor: Henry. Dependencia: artefactos de este cambio revisados para implementar. Evidencia: tests propios de las tres operaciones, campos extra, SQL/fecha/estado inyectados, tipos booleano/string/float, límites de página/ID/UGEL y exclusión mutua datos/error; ejemplos validados contra sus modelos y ninguna modificación del contrato HTTP.
- [x] 1.2 Añadir configuración propia de habilitación y timeout sin cambiar Settings HTTP; actualizar ejemplo de configuración y README del backend. Responsable: Juan; revisor: Jonathan. Dependencia: 1.1 en su parte de contrato; construcción independiente del grafo. Evidencia: tests de defecto deshabilitado/3000 ms, literales true/false, rango 100–10000 ms y fallo de valores inválidos sin filtrarlos; tests confirman que configurar la herramienta no cambia el arranque ni salud HTTP.

## 2. Herramienta ejecutable y controles SQL

- [x] 2.1 Implementar la fachada asíncrona con validación previa, control de habilitación y sesión propia por invocación dentro del hilo; establecer transacción PostgreSQL read-only y timeout local parametrizado. Documentar composición y ciclo de vida del Engine. Responsable: Juan; revisor: Henry, con Jonathan para operación. Dependencia: 1.1/1.2. Evidencia: tests de cero conexiones al rechazar/deshabilitar y tests PostgreSQL reales que comprueban read-only, bloqueo de escritura sin cambios, timeout real, rollback, liberación y reutilización posterior de conexión; no crear endpoints, tablas ni migraciones.
- [x] 2.2 Conectar las tres operaciones a plazas.catalogos/listar/detalle y sus schemas, con reloj Lima interno, origen SQL y límites de entrada documentados. Añadir ejemplos de invocación Python y tests junto a la implementación. Responsable: Juan; revisor: Henry. Dependencia: 2.1. Evidencia: PostgreSQL 16 con registros sintéticos muestra campos/fuentes reales, UGEL conocida/desconocida/vacía, catálogo solo público, paginación/orden, cierre igual a hoy y fecha pasada, CERRADA explícita, detalle privado/inexistente indistinguible e inyección SQL tratada como literal; comparar con HTTP bajo el mismo reloj de test.
- [x] 2.3 Implementar errores seguros e ID generado por invocación, sin datos parciales ni logs de argumentos; documentar las respuestas de fallo y recuperación. Responsable: Juan; revisor: Henry. Dependencia: 2.1/2.2. Evidencia: tests de entrada inválida, deshabilitación, ausencia, DB no disponible, SQLSTATE de timeout y excepción inesperada; comprobar UUID distinto por llamada, vacío exitoso frente a error, salida/logs sin URL/SQL/credenciales/texto de excepción y dos invocaciones simultáneas sin compartir sesión ni configuración.

## 3. Regresión, evidencia y revisión de entrega

- [x] 3.1 Ejecutar aceptación independiente de la herramienta con DB temporal PostgreSQL 16/pgvector y regresión de backend/contrato HTTP dentro del workspace; adaptar el runner compartido solo si un fixture propio necesita otra URL de pruebas, coordinado con Jonathan. Responsable: Juan; revisor: Jonathan. Dependencia: 2.1–2.3. Evidencia: comandos/commit/resultados reproducibles, tres operaciones desde Python sin LLM/HTTP/embeddings, cinco endpoints y schemas sin cambios, Ruff y OpenSpec 1.14.1 estrictos; CI descubre los tests nuevos sin omitir suites existentes y la aceptación real no se sustituye por dobles ni pruebas parciales.
- [x] 3.2 Presentar la entrega en PR pequeño con contrato, configuración, comportamiento y evidencia; registrar observaciones y revisión del consumidor Henry y de operación Jonathan sin atribuir aprobaciones. Responsable: Juan; revisor: Henry. Dependencia: 3.1. Evidencia: diff limitado a esta capacidad, README/contrato reproducibles, revisión de otro integrante registrada y pendientes de integración futura distinguidos del alcance aceptado; corregir observaciones antes de considerar lista la entrega.

## Evidencia de implementación

PR: https://github.com/WillimasRusbelths/WILLAKUY/pull/9.
Commit de código: `3d9c9cf013eb995a2d861b053e4e447f5389f604`.
CI completa aprobada: https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/39541335491.
206 pruebas Python y 45 subcasos, PostgreSQL 16/pgvector real, 19 pruebas Flutter,
navegador y contenedores aprobados. Evidencia y límites:
`docs/00-gestion/evidencia-herramienta-sql-juan.md`.
Tarea 3.2 completada: Juan comunicó en el chat la conformidad de Henry/Jonathan,
sin observaciones comunicadas. No equivale a una revisión formal APPROVED en GitHub.

## Workflow follow-up

- Integrar el PR únicamente con revisión y autorización; no hacer push directo a
  main, force-push ni fusionar automáticamente al terminar la implementación.
- Archivar solo después de implementación, pruebas reales, revisión e integración;
  consolidar entonces `consulta-sql-asistente` en specs vigentes y comprobarla.
- La tarea posterior de Henry conectará su grafo con esta interfaz y definirá
  acceso del canal, interpretación y salida al usuario mediante otro cambio SDD.
- Planificar el siguiente sprint con Elio/equipo y disponibilidad real; este cambio
  individual no crea un sprint separado ni compromete tareas ajenas.
