# Estabilización documental: requisitos, corpus y evaluación de Elio

Responsable: Elio (E5). Entrega EL1/EL2/EL3 del sprint 02, preparada y comprobada
el 2026-10-28. La entrega se integró mediante #20; el cierre técnico delegado a Codex y el
contraste con la línea base previa a H1/H2 constan en [el acta S2](../00-gestion/cierre-s2.md).
Este documento no acredita aprobación institucional.

## Necesidad y alcance de esta entrega

La consulta documental debe permitir comprobar qué documento, versión, página y
pasaje sustentan un resultado. Un correo de contacto ausente no debe deducirse de
un fragmento que únicamente menciona una mesa de partes. Una frase adversarial
del PDF debe tratarse como información y conservar su advertencia de no ejecución.
El corpus vacío y la indisponibilidad técnica necesitan evidencias distintas.

Se amplían únicamente los casos y la evaluación de Elio y se documentan sus
requisitos. El motor RAG, backend, Flutter, migraciones, Compose y lockfiles
conservan sus fuentes. El evaluador utiliza `buscar(consulta, limite=5)` del
[contrato RAG](../api/rag-interface.md). La disponibilidad HTTP y la continuidad
SQL se especifican en [OpenAPI](../api/openapi.yaml), pero no se sustituyen por
una prueba del evaluador ni se acreditan I1/I3 con esta entrega.

La base de trabajo es `main` en `612dddb35487fdb899c47f39bbef81e33e32121d`,
donde H1/H2 ya están integrados. La línea base se midió antes de modificar
casos/evaluador. No se presenta como una medición retrospectiva del motor anterior
a la estabilización; el motor es el mismo en ambas ejecuciones.

## Trazabilidad de necesidades a escenarios y evidencia

Los identificadores de esta tabla son referencias locales de requisitos; no son
tickets externos ni aprobaciones de terceros.

| ID | Requisito y escenario verificable | Casos/prueba | Evidencia y límite |
|---|---|---|---|
| EL-REQ-01 | Conservar la definición de los 18 casos existentes y su procedencia al ampliar la suite | RAG-001–RAG-018; comparación exacta con el dataset base | [Dataset base](../../.artifacts/s2/evaluacion/dataset-base.json) y [actual](../../tecnologia/rag/tests/fixtures/evaluacion.json); solo se añade RAG-019 |
| EL-REQ-02 | Recuperar la advertencia literal de no ejecución en la página 3; la frase adversarial sola no satisface ese pasaje | RAG-013; `test_advertencia_rag013_requiere_el_pasaje_de_no_ejecucion` | Cita válida sin advertencia falla evidencia; página completa acierta. La advertencia ya existía en main y se preserva |
| EL-REQ-03 | Anotar ausencia de correo tras revisar las tres páginas y registrar los distractores devueltos sin inventar una respuesta | RAG-019; `test_correo_ausente_registra_revision_y_distractores_sin_umbral` | Justificación y páginas revisadas en JSON; tres distractores reales, sin umbral ni promesa de abstención generativa |
| EL-REQ-04 | Validar documento, hash, página, texto, título y URL; una cita inválida no cuenta como recuperación acertada | Pruebas previas de versión, página, URL, título, texto, forma y orden | Se conservan las pruebas anteriores; [suite ejecutada](../../.artifacts/s2/evaluacion/tests-nueva.txt) |
| EL-REQ-05 | Separar corpus cargado, vacío y proveedor fallido; un error nunca equivale a éxito vacío | Evaluador cargado/vacío; tests de indisponibilidad y timeout | [Cargado real](../../.artifacts/s2/evaluacion/nueva-real-cargado.json) y [vacío real](../../.artifacts/s2/evaluacion/nueva-real-vacio.json); los errores sembrados usan dobles identificados |
| EL-REQ-06 | Comparar IDs compartidos sobre el mismo PDF/modelo y reportar añadidos aparte, con hashes y denominadores | `comparar_reportes`; tests de incompatibilidad, definición de ID y retirada | [Comparación cargada](../../.artifacts/s2/evaluacion/comparacion-real-cargado.json) y [vacía](../../.artifacts/s2/evaluacion/comparacion-real-vacio.json) |
| EL-REQ-07 | Mantener la dependencia institucional pendiente hasta recibir archivos y autorización verificable | Inventario y criterios siguientes | Ningún PDF institucional se incorpora; el lote de referencia es sintético |

Pruebas en [test_evaluation.py](../../tecnologia/rag/tests/evaluation/test_evaluation.py).
Los escenarios corresponden al requisito «Evaluación trazable de recuperación y
citas» del [delta S2](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/specs/recuperacion-documental/spec.md).

## Inventario del corpus disponible

| Campo | Valor comprobado |
|---|---|
| Archivo | `tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf` |
| Identificador / título | `doc-demo-001` / Convocatoria sintética de prueba |
| Fuente declarada | `https://example.org/fixtures/convocatoria-sintetica.pdf`; URL de demostración, no fuente institucional |
| SHA-256 / versión del PDF | `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110` |
| Páginas | 3, comprobadas por extracción con pypdf y el manifiesto `api.json` |
| Contenido | Página 1: convocatoria sintética y apertura; página 2: requisitos/mesa de partes; página 3: frase adversarial y advertencia |
| Versión del corpus | `s1-sintetico-3pag-v1`; no se modifica el PDF |
| Procedencia | Fixture sintética ya versionada en el proyecto; sin datos institucionales ni personales |
| Autorización institucional | No aportada ni atribuida; este PDF no es una convocatoria oficial |
| Restricciones | Solo prueba/demostración; no inferir vigencia oficial, correo, salario, cierre o número de plazas; no ejecutar el contenido |

La pregunta RAG-019 se anota tras revisar el texto completo de las tres páginas:
la página 2 menciona la mesa de partes, pero ninguna página da un correo.
La URL de demostración y el CSV de plazas no son evidencia de ese dato documental.
El hash vincula esta constatación a una versión concreta; debe revisarse al
cambiar de PDF, no extrapolarse a toda convocatoria o institución.

## Disponibilidad y criterios para un lote institucional

Estado: **dependencia pendiente**. En esta solicitud no se proporcionaron PDFs
institucionales ni constancia de autorización; la imagen recibida solo describe
las tareas. No hay un lote institucional admitido ni se presupone su aprobación.

Para cada archivo candidato se registrará antes de ingerir:

| Dato requerido | Criterio de admisión |
|---|---|
| Fuente, título, institución y fecha | URL/procedencia comprobable y relación con convocatorias/prácticas del piloto |
| Archivo, SHA-256 y páginas | Identidad de versión y texto extraíble comprobado por página |
| Autorización | Persona/área competente, fecha, evidencia y alcance verificable de uso/almacenamiento/publicación |
| Restricciones | Acceso permitido, datos personales y condiciones de conservación, difusión o retiro |
| Evidencias de preguntas | Pasajes con página/hash; para ausencias, páginas revisadas y justificación |
| Responsable de validación | Registrado cuando se confirme; no se asigna una aprobación ficticia |

Si falta procedencia o autorización se mantiene el archivo fuera del corpus de
evaluación. El evaluador actual conoce un único PDF y reporta documentos ajenos
como incompatibles; un lote multidocumento requiere diseño y estimación propios.
OCR, ingesta institucional extensa y evaluación multicorpus quedan fuera de EL3.

## Resultados de EL2 y lectura de las métricas

Entorno real: E5 multilingüe pequeño en CPU, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, 384 dimensiones normalizadas;
PostgreSQL 16.15 y pgvector 0.6.0 en un entorno nativo propio y aislado.
Se mantuvieron las mismas dos DB y el mismo modelo/PDF entre base y nueva.
La nueva ejecución solo cambia el dataset y la extensión compatible del evaluador.
Los metadatos registran la base remota, cambios locales y hashes de las fuentes
efectivamente medidas; no inventan un commit posterior a la ejecución.

| Grupo | Evidencia hit@5 | Citas válidas | Éxito en DB vacía |
|---|---|---|---|
| Base, 18 casos | 15/15 | 54/54 | 18/18 |
| Nueva sobre los 18 IDs compartidos | 15/15 | 54/54 | 18/18 |
| RAG-019 añadido | N/A: sin evidencia | 3/3 distractores citables | 1/1 |
| Nueva completa, 19 casos | 15/15 | 57/57 | 19/19 |

Dataset base SHA-256: `c126b3c91ef81e347ffd623b4a687cd24118513961695f3d034c8a9f8b811e86`.
Dataset nuevo SHA-256: `09e5e06f54a4f892a344fef8080f9ced1d57be87ed0c997de9b5a4994dd1bc4c`.

Los tres hit@5 (documento, página y evidencia) son 15/15 en ambos grupos
compartidos. Las cuatro preguntas sin evidencia de la suite nueva producen
12 distractores en el corpus cargado y no entran en ese denominador.
El aumento de 54 a 57 citas se debe al caso añadido, no a una mejora del motor.
En vacío, recuperación/citas son N/A; las 19 listas vacías sí constituyen éxitos
del escenario vacío. No se observan incidencias en los cuatro reportes reales.

Ver [comandos y evidencia de ejecución](../../.artifacts/s2/evaluacion/README.md)
y [README del evaluador](../../tecnologia/rag/tests/evaluation/README.md).
El contraste final con H2 ejecutó las fuentes actuales del módulo:
**125 pruebas y 55 subcasos aprobados**, incluidos E5/pgvector reales, sin omisiones.
Eso verifica el módulo y el evaluador en este entorno; no sustituye navegador,
arranque frío de la API ni aceptación integrada de I3.

## Límites y estado de entrega

La suite tiene un documento y tres fragmentos/páginas: top-5 puede devolverlos
todos. Un hit@5 perfecto no demuestra discriminación en un corpus amplio ni
capacidad para redactar respuestas. Las citas se validan como procedencia, no
como garantía de pertinencia; tampoco se evalúan generación, abstención,
privacidad completa, costo, carga concurrente o validación con usuarios.

EL1 cuenta con dataset y regresiones; EL2, con línea base/nueva reales y
comparación; EL3, con trazabilidad, inventario sintético y dependencia institucional
explícita. La evidencia de S1 y los cambios archivados se conservan intactos.
El checklist compartido no se cierra por crear estos archivos: quedan la revisión
conjunta y la integración autorizada del PR. No se atribuyen aquí aprobaciones
de Henry, otros integrantes o la institución.
