# Tasks

Plan de equipo. **Avance de implementación limitado a Elio en la sección 5**;
el resto conserva su estado propuesto. Cada casilla tiene
responsable único; las abreviaturas J/H/W/I/EL se usan en el diseño y en el sprint.
Rutas desde la raíz. Todas las estimaciones incluyen pruebas/documentación de la
tarea, no son horas trabajadas ni disponibilidad confirmada. Las tareas suman
4 h de entrega por integrante; añadir 1 h de coordinación/cierre y 1 h de reserva
por persona según `docs/00-gestion/sprint-02.md`. Sin revisores individuales:
revisión conjunta semanal con apoyo de Codex; cada autor prueba durante la semana.

Cada integrante entrega resultados y evidencia en su PR. Elio coordina la
actualización de este `tasks.md` compartido y del estado del sprint contrastando
esa evidencia. Los autores no editan simultáneamente el checklist desde sus ramas;
canalizan sus resultados a Elio para la actualización coordinada.

Cada integrante puede preparar y usar su propio PostgreSQL 16/pgvector aislado
siguiendo `docs/00-gestion/arranque-s1.md`. H2, EL2 y la regresión SQL J3 requieren
servicios reales disponibles y evidencia del entorno usado, no la reparación de
otra computadora por Jhonathan. I1 sigue siendo necesaria para recuperar y comprobar
el entorno de aceptación integrado de I3; no se da por resuelta con pruebas ajenas.

## 1. Juanjo — contratos y composición del backend

- [ ] 1.1 (J1, P0) Coordinar la interfaz propuesta D1/D3 antes de integrar consumidores. Responsable: Juanjo (E3). Rutas: `docs/api/rag-interface.md`, `docs/api/openapi.yaml` y pruebas de ejemplos en `tecnologia/backend/tests/test_contrato.py`, bajo propiedad exclusiva de E3. Dependencia: plan integrado y coordinación con Henry/Williams/Jhonathan; puede acordarse sobre el diseño sin esperar código RAG. Estimación: 0,50 h. Aceptación: operaciones preparar/comprobar/buscar, ruta de disponibilidad y tabla 200/422/503 acordadas y ejemplos verificables; publicar contrato runtime solo junto con J2/J3 para no romper inventario de rutas. Evidencia: registro de decisiones/compatibilidad en PR y ejemplos validados, sin atribuir aprobaciones no ocurridas.
- [ ] 1.2 (J2, P0) Integrar preparación gestionada por lifespan y disponibilidad documental independiente de SQL. Responsable: Juanjo (E3). Rutas: `tecnologia/backend/src/willakuy_backend/api.py`, `rag.py`; `tecnologia/backend/tests/test_preparacion_documental.py` (nuevo) y `tecnologia/backend/README.md`. Dependencia: J1; puede construir con proveedor de prueba, integración real requiere H1/H2. Estimación: 1,75 h. Aceptación: creación/carga fuera del event loop, una tarea/estado por proceso, 503 durante preparación/fallo, cierre observado, nueva comprobación sin cargar pesos y salud/plazas operativas si E5 falla. Evidencia: tests con preparación demorada/fallida, contadores de fábrica y cierre; README documenta estados y recuperación con reinicio.
- [ ] 1.3 (J3, P0) Completar regresión HTTP/SQL y pruebas de contratos del ciclo de vida. Responsable: Juanjo (E3). Rutas: `tecnologia/backend/tests/test_contrato.py`, `test_preparacion_documental.py`, `test_postgres.py` y `test_asistente_sql_postgres.py` si necesitan escenarios adicionales de aislamiento; documentación de contratos bajo E3. Dependencia: J1/J2, módulo real H1/H2 y PostgreSQL 16/pgvector real disponible, que Juanjo puede preparar aislado siguiendo la guía; no requiere recuperar otra computadora mediante I1. Estimación: 0,75 h. Aceptación: seis rutas propuestas verificadas; las cinco previas mantienen schemas/semántica, 422 antes de estado documental, 503 seguros, fallo de preparación recuperado por reinicio y DB recuperada sin recarga; herramienta SQL habilitada funciona mientras E5 falla. Conservar pruebas anteriores, adaptando explícitamente la de reintento de fábrica por búsqueda. Evidencia: pytest backend, aceptación SQL real y resultados sin secretos; no marcar con solo dobles.
- [ ] 1.4 (J4, P1) Documentar arquitectura integrada mínima y C4 de contexto/contenedores. Responsable: Juanjo (E3). Rutas: `docs/02-arquitectura-software/arquitectura-integrada.md` (nuevo), `docs/img/contexto-willakuy.svg`, `docs/img/contenedores-willakuy.svg` y `.drawio` de igual nombre en `docs/img/editables/`. Dependencia: descripción actual puede avanzar desde main; describir S2 como entregado solo tras J2/H1. Estimación: 1,00 h. Aceptación: vista de Flutter, API con RAG/E5 y herramienta SQL, PostgreSQL/pgvector e ingesta; sin LLM/grafo ficticio; enlazar histórico sin editarlo, imagen visible por ruta relativa y editable accesible. Evidencia: ambas parejas imagen/fuente y comprobación de enlaces/render en GitHub al publicar el PR, distinguiendo lo aún no publicado.

## 2. Henry — preparación y ciclo de vida del motor RAG

- [ ] 2.1 (H1, P0) Añadir preparación explícita/idempotente al encoder y al retriever. Responsable: Henry (E2). Rutas: `tecnologia/rag/src/willakuy_rag/embeddings/__init__.py`, `retrieval/__init__.py`, `tecnologia/rag/tests/test_preparacion_engine.py` (nuevo). Dependencia: J1 para contrato; construcción independiente sobre D1 mientras se coordina. Estimación: 2,00 h. Aceptación: solo un intento activo ante llamadas concurrentes, vector técnico real antes de éxito, modelo reutilizado, excepción sin estado parcial; mismo modelo/firmas/TLS/checksums y carga local, sin descargas ni consulta al corpus. Evidencia: tests con barrera/contador de carga y fallos sembrados, comparación de identidad/carga posterior; dobles solo en tests.
- [ ] 2.2 (H2, P0) Exponer comprobación documental y verificar preparación con E5/DB reales. Responsable: Henry (E2). Rutas: `tecnologia/rag/src/willakuy_rag/retrieval/__init__.py`, `vectordb/__init__.py` solo si la reutilización pública lo requiere; `tecnologia/rag/tests/test_real_engine.py`, `test_postgres_engine.py`, `test_model_artifacts.py`. Dependencia: H1, manifiesto verificado y PostgreSQL 16/pgvector real disponible, incluido un entorno aislado propio de Henry siguiendo la guía; no requiere que Jhonathan repare otra computadora mediante I1. Tests aislados de store pueden avanzar antes. Estimación: 1,25 h. Aceptación: comprobación sin codificar ni recargar, corpus vacío disponible, DB/firma incompatible como fallo, búsqueda posterior sin segunda carga; casos ausente/alterado siguen fallando. Evidencia: pytest de motor incluyendo `real_model`/`postgres`, revisión fija y dimensión normalizada reales; ninguna omisión presentada como integración.
- [ ] 2.3 (H3, P1) Documentar ciclo de vida del módulo y sus límites. Responsable: Henry (E2). Rutas: `tecnologia/rag/README.md` (nuevo). Dependencia: H1/H2 para descripción final; borrador sobre D1 puede avanzar. Estimación: 0,75 h. Aceptación: describir preparar/comprobar/buscar, concurrencia, errores, CPU, verificación, inicialización por proceso y diferencia CLI/API; enlaces a contratos coordinados por Juanjo y comandos reproducibles. Evidencia: ejemplos comprobados por Henry y documentación alineada con tests, sin duplicar ni editar el evaluador de Elio.

## 3. Williams — interacción documental Flutter

- [ ] 3.1 (W1, P0) Bloquear envíos duplicados y conservar correspondencia consulta/resultados. Responsable: Williams (E1). Rutas: `tecnologia/app/lib/presentation/documentos_page.dart`, `widgets/async_result.dart` solo si hace falta conservar sus consumidores; `tecnologia/app/test/consulta_widgets_test.dart`. Dependencia: contrato `buscar` existente; independiente de H/J/I, sin consumir la nueva comprobación. Estimación: 1,50 h. Aceptación: una llamada por botón/Enter/reintento, campo bloqueado durante espera, snapshot de consulta y guarda liberada en éxito/error/vacío/timeout; sin actualización al desmontar ni fragmentos anteriores asociados a una nueva consulta. Evidencia: tests widget con Completer/contador y respuestas tardías, sin subir timeout.
- [ ] 3.2 (W2, P0) Comprobar conservación de consulta/reintento y regresión Flutter. Responsable: Williams (E1). Rutas: mismos tests widget, `tecnologia/app/test/http_consulta_repository_test.dart`; ajustes de pantalla de W1 si los escenarios lo requieren. Dependencia: W1; 503 y repositorio doble permiten avanzar sin backend. Estimación: 1,50 h. Aceptación: conexión/503/timeout permiten un reintento de la consulta enviada aunque se haya editado un borrador; preserva citas, vacío y recorrido de plazas. Evidencia: `flutter analyze --no-pub`, `flutter test --no-pub`, build web con lockfile vigente y tests del presupuesto de 15 s; integración navegador final en I3.
- [ ] 3.3 (W3, P1) Documentar estructura de Flutter y recorridos modificados. Responsable: Williams (E1). Rutas: `tecnologia/app/README.md` (nuevo). Dependencia: W1/W2 para resultado final; inventario actual puede avanzar. Estimación: 1,00 h. Aceptación: separar data/domain/presentation, URL API, pendiente/error/reintento/borrador, citas y consulta conservada, límites y comandos; describir lo implementado y enlazar contratos, sin afirmar generación. Evidencia: pasos reproducidos y enlaces revisados; no se exige diagrama nuevo para este documento.

## 4. Jhonathan — disponibilidad local y aceptación reproducible

- [ ] 4.1 (I1, P0) Diagnosticar y recuperar exclusivamente PostgreSQL local de pruebas del entorno de aceptación integrado. Responsable: Jhonathan (E4). Rutas: configuración local ignorada de Compose/puertos, `docs/00-gestion/ejecucion-s2.md` (nuevo); `tecnologia/infra/compose.yaml` solo si hay defecto reproducible compartido. Dependencia: Docker/permiso local; independiente de H/J/W/E. Estimación: 1,00 h. Aceptación: identificar motor/contexto/contenedor/puerto/causa antes de corregir, PostgreSQL 16 y vector responden, DB temporal propia permite migrar y cerrar; no borrar volúmenes ni tocar datos ajenos. Si no puede recuperar, tarea bloqueada con causa concreta; no afirmar recuperación por un test superficial. Evidencia: comandos/resultados sanitizados y diferencias entre problema DB y preparación de E5; pruebas independientes continúan.
- [ ] 4.2 (I2, P0) Preparar secuencia operativa de disponibilidad y regresión CI sin cambiar versiones. Responsable: Jhonathan (E4). Rutas: `docs/00-gestion/arranque-s1.md` (guía operativa vigente, preservando evidencias históricas), `docs/00-gestion/ejecucion-s2.md`; `tecnologia/infra/compose.yaml`, `test_python.py`, `.github/workflows/sprint-01.yml` solo con ajuste necesario coordinado. Dependencia: D3/J1 para URL; I1 para validar ejecución, puede escribir la secuencia antes. Estimación: 0,75 h. Aceptación: SQL y disponibilidad documental se comprueban por separado; modelo se descarga/verifica explícitamente antes del arranque, sin precalentar proceso API; CI mantiene todas las suites y evidencia completa. Evidencia: Compose config, comandos de guía reproducidos y CI real cuando se publique, no validación de YAML presentada como CI aprobada.
- [ ] 4.3 (I3, P0) Extender aceptación a arranque frío/reinicio/fallos y ejecutar integración completa. Responsable: Jhonathan (E4). Rutas: `tecnologia/infra/acceptance.py`, `tecnologia/infra/tests/live_api.py`, tests del runner en `tecnologia/infra/tests/` si corresponden. Dependencia: diseño permite construir con procesos controlados; ejecución final requiere I1/I2, H1/H2, J2/J3, W1/W2 y EL1/EL2. Estimación: 1,50 h. Aceptación: proceso nuevo sin E5 residente, disponibilidad y primera consulta Flutter sin búsqueda previa, repetición tras reinicio, doble envío, modelo ausente/alterado con SQL operativo, recuperación y DB temporal caída/restaurada; separar tiempos y conservar timeout cliente. Evidencia: JSON por escenario/PID/commit/versiones/hashes, capturas/logs sin secretos y comandos completos, sin `--without-model` como aceptación final.
- [ ] 4.4 (I4, P1) Registrar resultado y limitaciones de ejecución, incluidas comprobaciones de diagramas. Responsable: Jhonathan (E4). Rutas: `docs/00-gestion/ejecucion-s2.md`, evidencia generada en `.artifacts/s2/` y enlaces a artefactos CI al existir. Dependencia: I1–I3 y parejas de diagramas J4 para comprobar sus enlaces. Estimación: 0,75 h. Aceptación: aprobado/fallido/bloqueado por comando y entorno, preparación separada de latencia, operación local frente a despliegue institucional pendiente; imágenes y editables accesibles en GitHub tras publicar, o pendiente explícito si sigue sin push. Evidencia: registro reproducible sin inventar resultados ni datos del despliegue.

## 5. Elio — requisitos, casos, corpus y evaluación

- [x] 5.1 (EL1, P0) Seleccionar brechas reales de casos y anotar evidencia/ausencia. Responsable: Elio (E5). Rutas: `tecnologia/rag/tests/fixtures/evaluacion.json`, `tecnologia/rag/tests/evaluation/test_evaluation.py` y fixtures propios de tests si hacen falta. Dependencia: evaluador/corpus S1 existentes; independiente de H/J/I. Estimación: 1,25 h. Aceptación: conservar IDs/casos y tests de cita errónea previos; añadir evidencia de la advertencia de no ejecución de página 3 y pregunta sin evidencia sobre correo de mesa de partes, con pasaje/hash o justificación de ausencia revisada en las tres páginas; sin cantidad artificial ni umbral. Evidencia: diff de casos, tests del evaluador y hash del dataset; dobles identificados como tales.
- [ ] 5.2 (EL2, P0) Ejecutar evaluación incremental real y comparar evidencia. Responsable: Elio (E5). Rutas: `tecnologia/rag/tests/evaluation/README.md`, `core.py` solo si un reporte necesita extenderse conservando compatibilidad; nuevos reportes `.artifacts/s2/evaluacion/` y resumen documental de EL3. Dependencia: EL1; puede probar el evaluador con dobles desde el inicio; ejecución real requiere modelo verificado y PostgreSQL 16/pgvector real disponible, incluido un entorno aislado propio de Elio siguiendo la guía, sin depender de reparar otra computadora mediante I1; contraste final H2. Estimación: 1,50 h. Aceptación: capturar línea base antes de cambios funcionales en su clon; corpus cargado/vacío separados, hit@5/citas con denominadores y hashes, negativos como distractores sin umbral inventado, errores nunca éxito vacío; comparar base/nueva con mismo corpus/modelo por IDs compartidos, separando casos añadidos. Evidencia: reportes JSON/Markdown reales y comandos; no reescribir reportes históricos de S1 ni confundir recuperación con generación.
- [x] 5.3 (EL3, P1) Documentar análisis/requisitos de estabilización y disponibilidad de corpus. Responsable: Elio (E5). Rutas: `docs/01-analisis-de-sistema/02-estabilizacion-documental.md` (nuevo), README de evaluación de EL2 bajo el mismo responsable. Dependencia: casos EL1 y resultados EL2 para cierre; inventario/criterios pueden avanzar sin esos resultados. Estimación: 1,25 h. Aceptación: trazabilidad de necesidad a escenarios y limitaciones; inventario de un lote pequeño si se proporcionan archivos y autorización verificable (fuente, hash, páginas, restricciones), o dependencia pendiente y corpus sintético identificado. Evidencia: documento con referencias a casos/reportes, sin atribuir autorización institucional ni incorporar PDFs no autorizados; evaluación multicorpus e ingesta institucional extensa quedan fuera de estas horas.

### Evidencia y estado de la entrega de Elio

- **EL1 verificada:** se conservan íntegros RAG-001–018 y las pruebas previas
  de cita errónea. RAG-013 ya contenía la advertencia de página 3 en la base leída;
  se añade una prueba específica de su pasaje, sin duplicar casos. Se agrega
  RAG-019 sobre correo de mesa de partes ausente en las tres páginas.
  36 tests unitarios pasan; dobles identificados en los reportes.
- **EL2 ejecutada con servicios reales; contraste H2 pendiente:**
  [CI aprobada](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40150574414),
  213 tests Python y 19 Flutter, OpenSpec y aceptación real existentes. Cuatro
  reportes E5/PostgreSQL con salida 0 en `.artifacts/s2/evaluacion/real-3b3783d4b691/`:
  base 15/15 hit@5 y 54/54 citas; nueva 15/15 y 57/57; vacío 18/18 y 19/19.
  Los 18 IDs compartidos se comparan por separado de RAG-019 (3 distractores).
  PostgreSQL 16.12/pgvector 0.8.1/E5 revisión fija, hashes y comandos registrados.
  La casilla EL2 sigue abierta porque H2 aún no está implementada/integrada:
  falta el contraste funcional final, no la ejecución real independiente.
- **EL3 verificada:**
  `docs/01-analisis-de-sistema/02-estabilizacion-documental.md` registra necesidades,
  escenarios, resultados reales, inventario/hash de la muestra sintética y restricciones.
  No se recibieron archivos/autorización institucional verificable; dependencia explícita.
- Base de trabajo: `75ca8a6a8e1ee8a3138b9a106f3f2c15fb94ccbd`. La base de casos
  se conserva como `evaluacion-s1-base.json`; hashes y comandos en el README de
  evaluación. Revisión conjunta y merge pendientes; no se atribuyen aprobaciones.

## Workflow follow-up

- Confirmar disponibilidad/fechas, integrar la planificación con autorización y
  crear entonces ramas cortas desde main actualizado en cada clon; nombres
  propuestos en el documento de sprint, ninguna creada ahora.
- Cada responsable implementa, prueba y documenta su entrega, aporta evidencia y
  propone PR; coordina interfaces durante la semana sin esperar a la reunión final.
- Elio coordina la actualización del checklist compartido y del estado del sprint
  contrastando los resultados y la evidencia de esos PR; los autores no lo editan
  simultáneamente desde sus ramas.
- Realizar revisión conjunta semanal con apoyo de Codex. Elio coordina su acta
  en el documento de sprint y registra participantes, evidencia y pendientes reales;
  cada uno dispone de 1 h de coordinación/cierre, fuera de las 4 h de tareas.
- No cerrar con fallos funcionales ni con aceptación real ausente. Tras integración
  y revisión autorizadas, consolidar los deltas y archivar; no se ejecuta ese flujo
  ni se marcan casillas durante esta planificación.

