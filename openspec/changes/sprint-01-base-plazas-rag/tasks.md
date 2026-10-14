# Tasks

Las tareas del producto empiezan pendientes; el grupo 0 registra la base compartida
verificada. La aplicación no está implementada. IDs locales, no tickets Jira. Las duraciones son
estimaciones iniciales de entrega con pruebas/documentación y no una garantía.
Presupuesto por persona: 4 h de entrega, 1 h coordinación/revisión, 1 h reserva.
Si no alcanza, dividir la entrega y registrar el criterio que siga pendiente.

Juan coordina artefactos y contrato; cada autor modifica solo las casillas de su
sección. Las tareas pueden avanzar en paralelo cuando sus dependencias lo permitan.
Las pruebas y documentación de cada módulo se entregan junto a ese módulo.

## 0. Base compartida para trabajar en paralelo

Responsable: Codex, por solicitud del usuario. Revisión del contrato por Juan,
Henry y Williams pendiente; los consumidores pueden desarrollar contra esta base
y proponer ajustes compatibles. No acredita aceptación del producto.

- [x] 0.1 Versionar contrato OpenAPI y contrato público RAG, fixtures sintéticas CSV/PDF con páginas conocidas y servidor HTTP local de ejemplos. Evidencia: contrato validado, PDF comprobado y pruebas HTTP de filtros, citas, entradas inválidas y errores; sin importar fixtures desde producción.
- [x] 0.2 Reasignar a Elio la evaluación del RAG, separar construcción aislada de integración y actualizar guía, tareas y ramas remotas sin perder trabajo ajeno. Evidencia: documentos consistentes y ramas verificadas en el remoto.

Evidencia de la base: OpenAPI 3.1 validado con openapi-spec-validator 0.7.2;
14 ejemplos de respuestas validados por JSON Schema; tres páginas/texto/hash del
PDF comprobados con pypdf; respuestas HTTP de cinco endpoints conformes al schema;
cuatro tests del mock pasan y OpenSpec valida en modo estricto. main y las cinco
ramas de tareas se publicaron con la misma base mediante push atómico sin force.
La rama anterior de documentación de Elio se conserva. Revisión humana del contrato
y pruebas del producto siguen pendientes; solo este grupo está completado.

## 1. S1-01 — Elio: evaluación del RAG

Rama: `test/s1-evaluacion-rag`. Revisor: Henry. Referencia: recuperacion-documental
y docs/api/rag-interface.md. Elio modifica evaluación, no el motor de Henry.

- [ ] 1.1 Ampliar fixtures/evaluacion.json con preguntas, página y evidencia esperadas verificadas en el PDF compartido; distinguir casos recuperables, sin evidencia y texto adversarial. Dependencia: 0.1, sin esperar el motor RAG ni muestras oficiales. Evidencia: referencias comprobables y revisión de Henry. Estimación: 60 min.
- [x] 1.2 Crear evaluador en tecnologia/rag/tests/evaluation que recibe un proveedor buscar según rag-interface.md, calcula acierto de página/documento en top-5 y detecta citas incompletas o incompatibles. Dependencia: 0.1 y casos 1.1. Evidencia: tests del evaluador con doble que cubren acierto, fallo y versión/página/URL incorrectas; no confundirlos con métricas del RAG real. Estimación: 90 min.
- [x] 1.3 Añadir comando y formato de reporte reproducible con casos/resultados, versión de corpus/modelo y métricas; comprobar corpus vacío y preguntas sin evidencia sin inventar umbral de abstención. Dependencia: 1.2. Evidencia: comandos ejecutados con doble claramente etiquetado; el comando admite proveedor real sin cambiar casos ni evaluador. Estimación: 45 min.
- [ ] 1.4 Ejecutar el mismo evaluador contra el paquete/DB/modelo reales de Henry y adjuntar reporte; revisar el recorrido de Williams. Dependencia solo para aceptación: 4.3/4.4 y 5.2/5.3. Evidencia: métricas reales separadas de tests del evaluador; incidencias verificables y revisión de Henry. Estimación: 45 min.

### Evidencia de S1-01 (entrega independiente de Elio)

- 1.1: implementación lista: 18 casos (12 recuperables, 3 sin evidencia y 3
  adversariales), con páginas y pasajes comprobados contra el PDF y su SHA-256.
  **La casilla sigue pendiente porque falta la revisión de Henry.**
- 1.2: evaluador asíncrono y pruebas en `tecnologia/rag/tests/evaluation/`;
  30 tests pasan, incluidos acierto/fallo, citas incompletas, documento/versión/
  página/URL incorrectos, corpus vacío, indisponibilidad, timeout y CLI.
- 1.3: comandos y formato en `tecnologia/rag/tests/evaluation/README.md`;
  reportes JSON/Markdown en `evaluation/reports/`: referencia (salida 0), vacío
  (salida 0) y fallos sembrados (salida 1 esperada). Son **dobles de prueba**,
  no métricas reales de Henry. El proveedor real se inyecta como factoría importable.
- 1.4: pendiente: `feat/s1-rag-pdf` continúa en la base `60932b4`, sin paquete,
  DB ni modelo reales. Revisión estática del cliente de Williams y guion integrado
  en `evaluation/integracion-pendiente.md`; no se atribuye ejecución Flutter real.
- Registro de comandos/limitaciones en `evaluation/reports/verificacion.md`.
  Solo 1.2/1.3 tienen comportamiento independiente verificado; el PR, la revisión
  humana y la aceptación integrada siguen pendientes. No se cierra S1-01 ni S1.

## 2. S1-03 — Juan Josué: contratos, backend y datos

Rama: `feat/s1-api-plazas`. Revisor: Williams para contrato; Henry para backend.
Referencias: consulta-plazas y desarrollo-reproducible; interfaz documental del diseño.

- [ ] 2.1 Revisar OpenAPI y rag-interface.md ya versionados con Henry/Williams; implementar validación y traducción de errores compatibles. Dependencia: 0.1; desarrollar inmediatamente contra el contrato inicial, revisión previa a cambios incompatibles. Evidencia: revisión de consumidores y tests de contrato del backend. Estimación: 45 min.
- [ ] 2.2 Crear manifiesto/lockfile de backend, aplicación y migraciones iniciales de plazas y corpus acordadas con Henry; añadir salud que consulta DB y tests de disponibilidad/error. Dependencia: 2.1 y entorno 3.1 para integrar. Evidencia: migración desde DB limpia; salud 200/503; fallo de configuración sin secretos; comandos documentados. Estimación: 60 min.
- [ ] 2.3 Implementar CLI CSV mínima y listado/filtro/detalle con vigencia America/Lima; entregar tests de fuente ausente, duplicados, vencidas, filtro vacío e ID no público. Dependencia: 2.2 y CSV sintético compartido 0.1, no la entrega de Elio. Evidencia: tests unitarios/integración y reingesta sin duplicación con reloj fijo; README del módulo con comandos exactos. Estimación: 90 min.
- [ ] 2.4 Implementar endpoint documental mediante proveedor inyectable según rag-interface.md; probar adaptador con doble solo en tests desde el inicio. Construcción: 0.1, sin esperar a Henry; aceptación integrada: 4.3. Evidencia: validación 422, traducción 503 y respuesta real con página esperada; sin datos hardcodeados en producción. Estimación: 45 min.

## 3. S1-02 — Jonathan: entorno y comprobaciones

Rama: `chore/s1-entorno-ci`. Revisor: Juan. Referencia: desarrollo-reproducible.

- [ ] 3.1 Fijar herramientas/imágenes compatibles y crear Compose en tecnologia/infra con PostgreSQL 16/pgvector y configuración de ejemplo; coordinar rutas con Juan. Dependencia: base compartida, ninguna implementación de compañero; entregar DB en PR separado de API/Flutter. Evidencia: configuración válida, DB accesible dentro del entorno y extensión disponible; sin credenciales reales en Git. Estimación: 60 min.
- [ ] 3.2 Incorporar el servicio API al entorno y documentar instalación, migración, ingestas y arranque de API/Flutter desde clon limpio con versiones y comandos ejecutados; aclarar recursos y descarga del modelo. Dependencia: 3.1, 2.2–2.4, 4.3 y base Flutter 5.1. Evidencia: guía ejecutada en sus directorios y comprobaciones de salud/plaza/documento con resultados. Estimación: 60 min.
- [ ] 3.3 Crear CI en .github/workflows empezando por OpenSpec y tests de tecnologia/infra/dev disponibles en la base; incorporar jobs de backend/RAG/Flutter en los PR que añaden esos módulos, con servicio DB y dependencias fijadas. Construcción inicial independiente; aceptación completa requiere 2.2–2.4, 4.4 y 5.4. Evidencia: ejecución del PR con pruebas realizadas, sin suites vacías ni omitir código nuevo; fallos informan estado fallido. Estimación: 75 min.
- [ ] 3.4 Revisar junto con Henry la reproducción por un compañero y documentar incidencias, recursos y pasos corregidos. Dependencia: 3.2 e integración de consumidores. Evidencia: registro de reproducción y documentación corregida; no afirmar despliegue institucional. Estimación: 45 min.

## 4. S1-04 — Henry: recuperación documental

Rama: `feat/s1-rag-pdf`. Revisor: Juan. Referencia: recuperacion-documental.

- [ ] 4.1 Crear paquete willakuy_rag instalable y CLI de PDF con extracción por página, chunks y metadatos; respetar rag-interface.md e incluir tests de archivo inválido/sin texto y numeración de páginas. Dependencia: 0.1, no Elio ni backend; usar PDF sintético compartido. Evidencia: texto/página coinciden con PDF y no se simula OCR; guía de uso del módulo. Estimación: 60 min.
- [ ] 4.2 Verificar y fijar un modelo CPU multilingüe real, su revisión/dimensión y normalización; generar embeddings y registrar configuración con dependencias bloqueadas. Dependencia: 4.1. Evidencia: instalación/ejecución reproducible, vectores reales y prueba de incompatibilidad de modelo/dimensión. Estimación: 60 min.
- [ ] 4.3 Implementar persistencia y recuperación hasta cinco resultados conforme a rag-interface.md; Henry entrega esquema/migraciones RAG en archivos propios coordinados con Juan y tests de reingesta/corpus vacío/fallo de embeddings. Construcción del repositorio aislada de FastAPI; integración requiere 4.2, Alembic 2.2 y DB 3.1. Evidencia: hash no duplica, resultados conservan documento/página/URL y paquete consumible por API. Estimación: 60 min.
- [ ] 4.4 Ejecutar una prueba funcional con modelo y DB reales que encuentre la página esperada; comprobar texto malicioso como datos y documentar límites frente a generación RAG. Dependencia: 4.3. Evidencia: comandos/resultados del test y casos negativos, sin sustituirlo por un mock; facilitar ejecución de CI a Jonathan. Estimación: 60 min.

## 5. S1-05 — Williams: cliente web mínimo

Rama: `feat/s1-flutter-consulta`. Revisores: Elio para UX y Juan para contrato.
Referencia: cliente-consulta.

- [ ] 5.1 Crear proyecto Flutter con versión y lockfile, URL de API configurable y repositorio de datos compatible con OpenAPI; entregar guía de arranque y test de configuración. Dependencia: 0.1; usar mock HTTP local para desarrollo sin esperar backend y usar API real en aceptación. Evidencia: análisis/build web completados, sin fixture empaquetada ni fallback ficticio en producción. Estimación: 60 min.
- [ ] 5.2 Implementar listado, filtro y detalle con estado/fuente, más tests de widgets para interacción, vacío y error/reintento. Dependencia: 5.1; 2.3 para integración real. Evidencia: pruebas pasan y recorrido real muestra el ID solicitado y su fuente. Estimación: 60 min.
- [ ] 5.3 Implementar consulta documental mostrando fragmento, título, página y fuente como texto; añadir tests de presentación y error. Dependencia: 5.1; 2.4 para integración. Evidencia: pregunta de referencia muestra el fragmento correcto sin presentarlo como respuesta generada. Estimación: 60 min.
- [ ] 5.4 Ejecutar los dos recorridos con API/DB/modelo reales y documentar arranque, errores y reintento; adjuntar resultados de análisis/tests/build. Dependencia: 5.2/5.3 y módulos integrados. Evidencia: guía reproducible, revisión de Elio/Juan y comprobaciones que Jonathan pueda ejecutar en CI. Estimación: 60 min.

## 6. Integración y cierre compartido

Este grupo comprueba la integración; no sustituye las pruebas de cada módulo.
Se realiza dentro del tiempo de coordinación/revisión y reserva del equipo.

- [ ] 6.1 Integrar PR revisados en orden base → contratos/entorno/migraciones → consumidores; sincronizar ramas sin force-push. Responsable: Juan; revisor: Jonathan. Dependencia: grupos 1–5. Evidencia: PR revisados, CI aplicable en verde y ninguna dependencia omitida.
- [ ] 6.2 Reproducir desde otro clon los dos recorridos y los fallos de DB/PDF/API; registrar commit, comandos y resultados. Responsable: Jonathan; ejecuta/revisa: Henry con otro integrante disponible. Dependencia: 6.1. Evidencia: acta de reproducción en docs/00-gestion sin secretos ni aprobaciones ficticias.
- [ ] 6.3 Demostrar el objetivo común, registrar pendientes reales y preparar el siguiente sprint con la capacidad observada. Responsable: Elio; revisor: equipo. Dependencia: 6.2. Evidencia: cierre de S1 con criterios cumplidos o pendientes y backlog siguiente, sin declarar RAG generativo terminado.

## Workflow follow-up

- Archivar el cambio solo después de los PR integrados, evidencia y revisión del equipo.
- Verificar las especificaciones consolidadas tras archivar antes de proponer el siguiente cambio.
- La actualización de Overleaf y reconciliación con la constitución externa quedan
  pendientes fuera de la entrega técnica de Elio; no bloquean construcción ni fixtures.
- La selección de muestras oficiales autorizadas sigue pendiente para el piloto;
  los resultados con material sintético no acreditan validación institucional.
