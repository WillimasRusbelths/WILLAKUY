# Tasks

Todas las tareas empiezan pendientes. Los artefactos están preparados, pero la
aplicación no está implementada. IDs locales, no tickets Jira. Las duraciones son
estimaciones iniciales de entrega con pruebas/documentación y no una garantía.
Presupuesto por persona: 4 h de entrega, 1 h coordinación/revisión, 1 h reserva.
Si no alcanza, dividir la entrega y registrar el criterio que siga pendiente.

Juan coordina artefactos y contrato; cada autor modifica solo las casillas de su
sección. Las tareas pueden avanzar en paralelo cuando sus dependencias lo permitan.
Las pruebas y documentación de cada módulo se entregan junto a ese módulo.

## 1. S1-01 — Elio: base y muestras

Rama: `docs/s1-alcance-rag`. Revisor: Henry. Referencia: constitución y alcance.

- [ ] 1.1 Confirmar disponibilidad, fechas de S1 y corpus inicial; reconciliar la constitución externa y el DEDS con RAG y registrar acuerdos o pendientes en docs/00-gestion. Dependencia: base compartida. Evidencia: revisión de Henry y registro de exclusiones corregidas o de actualización externa pendiente. Estimación: 60 min.
- [ ] 1.2 Entregar metadatos de una muestra de plazas y un PDF con texto y evidencia de página; verificar procedencia/permisos y distinguir ejemplos sintéticos. Dependencia: 1.1. Evidencia: casos de referencia con URL y página esperada; una plaza vigente, otra vencida y una fila inválida, sin datos personales. Estimación: 90 min.
- [ ] 1.3 Registrar criterios de aceptación de los dos recorridos con Juan, Henry y Williams y preparar instrucciones de comprobación manual. Dependencia: 1.2 y acuerdo de contrato 2.1. Evidencia: preguntas/resultados esperados trazados a las cuatro specs y revisados por Henry. Estimación: 45 min.
- [ ] 1.4 Revisar la UX mínima y documentar qué comportamiento puede verificar un usuario. Dependencia: entrega 5.2/5.3. Evidencia: revisión del PR de Williams con resultados concretos, sin afirmar aprobación institucional. Estimación: 45 min.

## 2. S1-03 — Juan Josué: contratos, backend y datos

Rama: `feat/s1-api-plazas`. Revisor: Williams para contrato; Henry para backend.
Referencias: consulta-plazas y desarrollo-reproducible; interfaz documental del diseño.

- [ ] 2.1 Versionar docs/api/openapi.yaml con los endpoints del diseño, ejemplos, validación y errores; acordar respuesta documental y empaquetado RAG con Henry/Williams. Dependencia: base compartida; usar muestras sintéticas identificadas si 1.2 sigue pendiente. Evidencia: contrato validado y revisión de ambos consumidores. Estimación: 45 min.
- [ ] 2.2 Crear manifiesto/lockfile de backend, aplicación y migraciones iniciales de plazas y corpus acordadas con Henry; añadir salud que consulta DB y tests de disponibilidad/error. Dependencia: 2.1 y entorno 3.1 para integrar. Evidencia: migración desde DB limpia; salud 200/503; fallo de configuración sin secretos; comandos documentados. Estimación: 60 min.
- [ ] 2.3 Implementar CLI CSV mínima y listado/filtro/detalle con vigencia America/Lima; entregar tests de fuente ausente, duplicados, vencidas, filtro vacío e ID no público. Dependencia: 2.2 y muestra 1.2 o fixture explícita. Evidencia: tests unitarios/integración y reingesta sin duplicación; README del módulo con comandos exactos. Estimación: 90 min.
- [ ] 2.4 Conectar el endpoint documental al paquete de Henry y verificar correspondencia con OpenAPI, parámetros y error recuperable; entregar tests del adaptador. Dependencia: 2.1 y 4.3; integrar después de sus PR. Evidencia: solicitud real devuelve la página esperada y 422/503 cuando corresponde, sin resultados hardcodeados. Estimación: 45 min.

## 3. S1-02 — Jonathan: entorno y comprobaciones

Rama: `chore/s1-entorno-ci`. Revisor: Juan. Referencia: desarrollo-reproducible.

- [ ] 3.1 Fijar herramientas/imágenes compatibles y crear Compose en tecnologia/infra con PostgreSQL 16/pgvector y configuración de ejemplo; coordinar rutas con Juan. Dependencia: 2.1; DB puede arrancar antes de que exista API. Evidencia: configuración válida, DB accesible dentro del entorno y extensión disponible; sin credenciales reales en Git. Estimación: 60 min.
- [ ] 3.2 Incorporar el servicio API al entorno y documentar instalación, migración, ingestas y arranque de API/Flutter desde clon limpio con versiones y comandos ejecutados; aclarar recursos y descarga del modelo. Dependencia: 3.1, 2.2–2.4, 4.3 y base Flutter 5.1. Evidencia: guía ejecutada en sus directorios y comprobaciones de salud/plaza/documento con resultados. Estimación: 60 min.
- [ ] 3.3 Crear CI en .github/workflows para OpenSpec y comprobaciones reales del código incorporado de backend/RAG y Flutter; incluir servicio DB, tests y construcción mínima con dependencias fijadas. Dependencia: manifiestos y tests de 2.2–2.4, 4.4 y 5.4. Evidencia: ejecución del PR con pruebas realizadas, sin suites vacías; fallo de una comprobación informa estado fallido. Estimación: 75 min.
- [ ] 3.4 Revisar junto con Henry la reproducción por un compañero y documentar incidencias, recursos y pasos corregidos. Dependencia: 3.2 e integración de consumidores. Evidencia: registro de reproducción y documentación corregida; no afirmar despliegue institucional. Estimación: 45 min.

## 4. S1-04 — Henry: recuperación documental

Rama: `feat/s1-rag-pdf`. Revisor: Juan. Referencia: recuperacion-documental.

- [ ] 4.1 Crear el paquete RAG instalable y CLI de PDF con extracción por página, chunks y metadatos; incluir tests de archivo inválido/sin texto y numeración de páginas. Dependencia: acuerdo de interfaz 2.1; muestra 1.2 o PDF sintético identificado. Evidencia: texto y página coinciden con el PDF y no se simula OCR; guía de uso del módulo. Estimación: 60 min.
- [ ] 4.2 Verificar y fijar un modelo CPU multilingüe real, su revisión/dimensión y normalización; generar embeddings y registrar configuración con dependencias bloqueadas. Dependencia: 4.1. Evidencia: instalación/ejecución reproducible, vectores reales y prueba de incompatibilidad de modelo/dimensión. Estimación: 60 min.
- [ ] 4.3 Persistir documento/fragmentos y recuperar hasta cinco resultados con citas mediante la interfaz acordada; incluir tests de reingesta idéntica, corpus vacío y fallo de embeddings. Dependencia: 4.2, esquema 2.2 y DB 3.1. Evidencia: mismo hash no duplica y resultados conservan documento, página y URL; la API puede consumir el paquete. Estimación: 60 min.
- [ ] 4.4 Ejecutar una prueba funcional con modelo y DB reales que encuentre la página esperada; comprobar texto malicioso como datos y documentar límites frente a generación RAG. Dependencia: 4.3. Evidencia: comandos/resultados del test y casos negativos, sin sustituirlo por un mock; facilitar ejecución de CI a Jonathan. Estimación: 60 min.

## 5. S1-05 — Williams: cliente web mínimo

Rama: `feat/s1-flutter-consulta`. Revisores: Elio para UX y Juan para contrato.
Referencia: cliente-consulta.

- [ ] 5.1 Crear proyecto Flutter con versión y lockfile, URL de API configurable y repositorio de datos compatible con OpenAPI; entregar guía de arranque y test de configuración. Dependencia: 2.1. Evidencia: análisis y construcción web completados sin URL privada o fixture activada en producción. Estimación: 60 min.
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
- Elio actualiza el documento Overleaf con la decisión de incorporar RAG al MVP1;
  si no hay acceso al original, mantiene explícitamente pendiente la actualización externa.
