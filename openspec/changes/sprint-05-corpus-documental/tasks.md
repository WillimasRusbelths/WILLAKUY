## 1. Henry

- [x] 1.1 (H1) Preparar la prueba de varios documentos y reemplazo de versión. Responsable Henry. Rutas: tecnologia/rag/tests/. Dependencia: Inventario propuesto y convención de IDs de EL1. Estimación: 2 h. Aceptación: Los fragmentos de la versión anterior quedan fuera de la recuperación y se conserva la procedencia real. Evidencia: Prueba PostgreSQL con versiones y fuentes.
- [x] 1.2 (H2) Verificar aislamiento y recuperación con E5 real. Responsable Henry. Rutas: tecnologia/rag/tests/evaluation/ y pruebas de integración RAG. Dependencia: H1 y casos EL1. Puede preparar la ejecución antes. Estimación: 2 h. Aceptación: Los documentos del otro corpus quedan fuera y el reporte identifica el top-5 con IDs y páginas esperados. Evidencia: Reporte por caso y revisión fija de E5.

## 2. Juanjo

- [x] 2.1 (J1) Versionar el formato de inventario y su validación. Responsable Juanjo. Rutas: docs/api y tecnologia/rag/src/willakuy_rag/ingestion. Dependencia: Independiente. Coordina campos con Elio y Henry. Estimación: 2 h. Aceptación: Se rechazan campos inválidos, hashes discordantes, duplicados y muestras institucionales sin referencia de autorización. Evidencia: Pruebas con inventario válido e inválido.
- [x] 2.2 (J2) Conectar la validación al procedimiento de ingesta manual. Responsable Juanjo. Rutas: tecnologia/rag/src/willakuy_rag/cli.py y pruebas de CLI. Dependencia: J1 y CLI existente. Estimación: 2 h. Aceptación: Un lote sintético se procesa por documento con salida verificable y se puede repetir sin duplicar versiones. Evidencia: Pruebas de CLI y ejemplo operativo.

## 3. Williams

- [x] 3.1 (W1) Mostrar identidad y versión en las fuentes de Documentos. Responsable Williams. Rutas: tecnologia/app/lib/presentation/documentos_page.dart y widgets asociados. Dependencia: GET documental vigente en main. Estimación: 2 h. Aceptación: Cada fragmento muestra sus datos de origen y mantiene el enlace correcto. Evidencia: Captura o prueba de widget con dos documentos del mismo título.
- [x] 3.2 (W2) Verificar la interacción y los estados de la búsqueda multidocumento. Responsable Williams. Rutas: tecnologia/app/test y README de Flutter. Dependencia: W1. Puede preparar los casos con dobles. Estimación: 2 h. Aceptación: Dos resultados con fuentes distintas se presentan correctamente y una búsqueda vacía no conserva resultados ajenos. Evidencia: flutter analyze, test y build.

## 4. Jhonathan

- [x] 4.1 (I1) Preparar el entorno aislado de aceptación del corpus. Responsable Jhonathan. Rutas: tecnologia/infra/tests y docs/00-gestion/ejecucion-s5.md. Dependencia: Servicios base de main. Coordina con J1 y J2. Estimación: 2 h. Aceptación: El entorno arranca con E5 y PostgreSQL de prueba y prepara un inventario reproducible. Evidencia: Comandos, versiones y registro de ingesta.
- [x] 4.2 (I2) Ejecutar la aceptación integrada del corpus y Flutter. Responsable Jhonathan. Rutas: tecnologia/infra y reportes de CI. Dependencia: J2, H2, W2, EL1 e I1. Estimación: 2 h. Aceptación: Se consulta cada documento, se verifica el reemplazo de versión y se abre la fuente correcta desde Flutter. Evidencia: Resultados por caso, capturas y commit.

## 5. Elio

- [x] 5.1 (EL1) Preparar los documentos sintéticos y los casos esperados. Responsable Elio. Rutas: tecnologia/rag/tests/fixtures y docs/01-analisis-de-sistema/05-corpus-documental.md. Dependencia: Independiente. Coordina inventario con Juanjo y IDs con Henry. Estimación: 2 h. Aceptación: Dos documentos, una revisión y casos con pasajes, páginas y distractores anotados. Evidencia: PDF sintéticos, metadatos y casos versionados.
- [ ] 5.2 (EL2) Contrastar la evaluación y registrar procedencia del lote. Responsable Elio. Rutas: docs/01-analisis-de-sistema/05-corpus-documental.md y matriz de evaluación. Dependencia: EL1, H2 e I2. Autorización si se incorpora corpus institucional. Estimación: 1,5 h. Aceptación: Cada caso tiene resultado y evidencia. Las muestras sin autorización quedan registradas como pendientes. Evidencia: Matriz y revisión conjunta.

## Evidencia técnica del Sprint 5

- H1 y H2. [Entrega de Henry](../../../docs/00-gestion/entrega-henry-s5.md).
- J1, J2 y EL1. [Inventario, ingesta y casos](https://github.com/WillimasRusbelths/WILLAKUY/pull/41).
- W1 y W2. [Entrega Flutter y CI](https://github.com/WillimasRusbelths/WILLAKUY/pull/44).
- I1 e I2. [Ejecución con el lote EL1](../../../docs/00-gestion/ejecucion-s5.md)
  y [evidencias de Actions](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44405835073/artifacts/14475121197).
- EL2. [Contraste técnico H2 e I2](../../../docs/01-analisis-de-sistema/05-corpus-documental.md#contraste-técnico-de-h2-e-i2)
  registrado. La casilla se completa después de registrar la decisión del equipo.

## Seguimiento del Sprint 4

- [ ] Elio coordina la revisión de la matriz del Sprint 4. Cada integrante
  contrasta su parte con la evidencia, y Elio registra la decisión conjunta en
  EL2 del Sprint 4. Estimación de seguimiento para Elio: 0,5 h, dentro de la
  capacidad de coordinación. Referencia: [PR #39](https://github.com/WillimasRusbelths/WILLAKUY/pull/39).
  La revisión corre en paralelo con S5. El cierre del S4 se registra en su
  planificación tras la revisión y la integración.
