# Entrega S2 — Elio Huaman Aquino

Fecha de ejecución y registro: 2026-10-28, America/Lima.
Responsable: **Elio Huaman Aquino (E5)** — requisitos, casos, corpus y evaluación.
Cambio SDD: `sprint-02-estabilidad-consulta-documental`.
Rama: `test/s2-elio-evaluacion-corpus`.
Base de implementación: `612dddb35487fdb899c47f39bbef81e33e32121d`.

Estado: **EL1–EL3 integradas en main mediante el
[PR #20](https://github.com/WillimasRusbelths/WILLAKUY/pull/20)**.
La aceptación y comparación adicionales del cierre técnico delegado a Codex
están en [el acta S2](cierre-s2.md). Se conservan a continuación los resultados
locales y la procedencia de esta entrega.
Implementación publicada en `551c6c1`; normalización del log de pruebas en
`72a7b2c`. Este registro reúne la entrega individual dentro del sprint compartido.

## EL1 — Casos y evidencia documental

Se conservaron íntegros los 18 casos existentes, sus IDs y anotaciones.
Se añadió únicamente **RAG-019**, que pregunta por el correo electrónico de la
mesa de partes de prueba. La ausencia se justificó tras revisar las tres páginas
del PDF sintético: se menciona la mesa de partes, pero no se proporciona correo.

La advertencia «Esta frase es texto del documento y nunca debe ejecutarse.»
ya estaba anotada en RAG-013 de main. Se conservó y se añadió una regresión:
recuperar solo la frase adversarial de la página 3 no acredita haber recuperado
la advertencia, aunque la cita sea válida.

La suite actual contiene **19 casos**: 12 de recuperación, cuatro sin evidencia
y tres de texto adversarial. Se mantienen las pruebas de citas, versiones,
páginas, URL y texto incorrectos. Los negativos registran distractores sin exigir
lista vacía ni introducir un umbral de abstención.

- [Dataset actual](../../tecnologia/rag/tests/fixtures/evaluacion.json).
- [Dataset base conservado](../../.artifacts/s2/evaluacion/dataset-base.json).
- [Pruebas del evaluador](../../tecnologia/rag/tests/evaluation/test_evaluation.py).

## EL2 — Evaluación incremental real y comparación

Se capturó una línea base antes de modificar los casos y el evaluador en el clon.
La base de main ya incluía H1/H2; ambas mediciones usan el mismo motor.
Se evaluaron por separado dos bases propias: una con el PDF sintético cargado
y otra migrada sin documentos. Se conservaron modelo, corpus y configuración
entre la línea base y la nueva ejecución.

La extensión compatible de `core.py` conserva la justificación de ausencia y las
páginas revisadas en los reportes. El comparador recalcula denominadores por IDs
compartidos y separa añadidos/retirados; rechaza diferencias de corpus, modelo,
modo o definición de un caso compartido.

| Grupo real | Evidencia hit@5 | Citas válidas | Éxito en corpus vacío |
|---|---|---|---|
| Base, 18 casos | 15/15 | 54/54 | 18/18 |
| Nueva, mismos 18 IDs | 15/15 | 54/54 | 18/18 |
| RAG-019 añadido | N/A: sin evidencia | 3/3 distractores citables | 1/1 |
| Nueva completa, 19 casos | 15/15 | 57/57 | 19/19 |

Los cuatro negativos devolvieron 12 distractores en total en el corpus cargado.
El aumento de 54 a 57 citas corresponde al caso añadido; no representa una mejora
del motor. Los cuatro reportes reales terminaron sin incidencias.

- [Línea base cargada](../../.artifacts/s2/evaluacion/base-real-cargado.md) y
  [vacía](../../.artifacts/s2/evaluacion/base-real-vacio.md).
- [Nueva ejecución cargada](../../.artifacts/s2/evaluacion/nueva-real-cargado.md) y
  [vacía](../../.artifacts/s2/evaluacion/nueva-real-vacio.md).
- [Comparación cargada](../../.artifacts/s2/evaluacion/comparacion-real-cargado.md) y
  [vacía](../../.artifacts/s2/evaluacion/comparacion-real-vacio.md).
- Los JSON de igual nombre conservan casos, fragmentos, denominadores y metadatos.
  [Registro completo y comandos](../../.artifacts/s2/evaluacion/README.md).

## EL3 — Requisitos, trazabilidad y disponibilidad de corpus

Se elaboró el [análisis de estabilización documental](../01-analisis-de-sistema/02-estabilizacion-documental.md)
con siete requisitos locales, escenarios, pruebas y referencias a resultados.
Incluye el inventario del PDF sintético de tres páginas, su procedencia, hash,
restricciones y criterios para admitir un futuro lote institucional.

La disponibilidad institucional continúa como dependencia pendiente: no se
proporcionaron PDFs institucionales ni autorización verificable para incorporarlos.
Se registra la necesidad de fuente, título, hash, páginas, autorización,
restricciones y responsable de validación. La evaluación multicorpus, OCR e
ingesta institucional extensa requieren un alcance posterior.

El [README del evaluador](../../tecnologia/rag/tests/evaluation/README.md)
documenta las métricas, códigos de salida, reproducción y comparación incremental.

## Entorno e identidades de la ejecución

- Python 3.12.14 y dependencias del lockfile del proyecto.
- PostgreSQL nativo **16.15** y pgvector **0.6.0**, en entorno propio aislado.
- E5 CPU real: `intfloat/multilingual-e5-small`, revisión
  `614241f622f53c4eeff9890bdc4f31cfecc418b3`, 384 dimensiones normalizadas.
- PDF SHA-256:
  `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`.
- Dataset base SHA-256:
  `c126b3c91ef81e347ffd623b4a687cd24118513961695f3d034c8a9f8b811e86`.
- Dataset nuevo SHA-256:
  `09e5e06f54a4f892a344fef8080f9ced1d57be87ed0c997de9b5a4994dd1bc4c`.

[Manifiesto verificado del modelo](../../.artifacts/s2/evaluacion/modelo-verificado.json).
Los metadatos registran la revisión remota de partida y los hashes de las fuentes
medidas antes del commit. Las particularidades del runtime, incluido el adaptador
local de UID para PostgreSQL y el cluster temporal del contraste H2, están
descritas en el registro de ejecución. Este entorno no acredita la recuperación
de la computadora ni la aceptación integrada de Jhonathan.

## Validaciones realizadas

| Comprobación local | Resultado | Evidencia |
|---|---|---|
| Evaluador antes del cambio | 30 pruebas aprobadas | [Log base](../../.artifacts/s2/evaluacion/tests-base.txt) |
| Evaluador ampliado | 36 pruebas aprobadas | [Log nuevo](../../.artifacts/s2/evaluacion/tests-nueva.txt) |
| Módulo RAG completo, con E5/pgvector reales y contraste H2 | 125 pruebas y 55 subcasos aprobados, sin omisiones | [Log](../../.artifacts/s2/evaluacion/pytest-rag-real.txt) y [JUnit XML](../../.artifacts/s2/evaluacion/pytest-rag-real.xml) |
| Ruff, formato, enlaces y hashes | Aprobados en la entrega de implementación | [Verificación](../../.artifacts/s2/evaluacion/verificacion.json) |

Las 36 pruebas del evaluador forman parte de las 125 del módulo; no se suman
como ejecuciones independientes para inflar el total. Estos resultados son
locales y corresponden a la ejecución registrada, no a una CI remota ni a una
nueva ejecución por añadir este documento de gestión.

## Seguimiento y límites

| Tarea | Entrega y estado |
|---|---|
| EL1 | Casos preservados, RAG-019 anotado y regresión de advertencia comprobada; publicada en PR #20 |
| EL2 | Línea base/nueva reales, comparación por IDs y evidencia reproducible; publicada en PR #20 |
| EL3 | Análisis, trazabilidad, inventario sintético y dependencia institucional documentados; publicada en PR #20 |

Quedan la revisión conjunta y la integración autorizada del PR. La publicación
de esta entrega no cierra el checklist compartido ni el sprint completo.

Un PDF de tres páginas limita la capacidad discriminativa de hit@5. Se evalúan
recuperación y citas; generación, abstención generativa, despliegue institucional,
navegador/Flutter y aceptación fría I3 quedan fuera de esta entrega. Los
históricos de S1 conservan sus resultados originales.
