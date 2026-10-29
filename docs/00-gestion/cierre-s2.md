# Cierre técnico — Sprint 02

Fecha: 28 de octubre de 2026, America/Lima.
**Estado: cerrado técnicamente; apto para planificar el Sprint 3.**

Williams autorizó a Codex completar, corregir, revisar e integrar los pendientes y
cerrar S2. La ejecución y revisión técnica final corresponden a Codex; este acta
no atribuye una reunión de los cinco, firmas, aprobación institucional ni horas
humanas trabajadas. Se mantienen los autores de las entregas originales.

## Resultado y alcance

S2 estabiliza el arranque de recuperación documental y su interacción web:
preparación E5 en segundo plano por proceso, disponibilidad documental separada
de SQL, una búsqueda pendiente por pantalla, consulta/reintento coherentes y
aceptación reproducible con fallos reales. Flutter conserva sus 15 segundos.
No se añadieron versiones, dependencias, migraciones ni cambios de lockfiles.

## Revisión de entregas y correcciones

| Entrega | Integración y evidencia |
|---|---|
| J1–J3 | PR #18: contrato de seis rutas, lifespan, disponibilidad, regresión SQL/HTTP y aislamiento de E5 |
| J4 | PR #18/#19: arquitectura, dos SVG C4 y dos fuentes drawio; XML, enlaces y renders locales revisados |
| H1/H2 | PR #15/#16: preparación concurrente/idempotente, lectura de disponibilidad y reutilización de E5 |
| H3 | PR #17 incorporado por #21; se corrigieron rótulos de propuesta, estado del backend y uso de `app.state.documental` |
| W1–W3 | PR #13 incorporado por #21: cuatro archivos originales preservados; 13 escenarios nuevos y documentación |
| I1 | Diagnóstico local de #12 conservado por su continuación I2; se distingue la prueba DDL inicial de la migración Alembic real posterior |
| I2 | Guía operativa y evidencia actualizadas; corregida la ruta errónea de disponibilidad del borrador I2 |
| I3 | Aceptación extendida en #21: procesos fríos, primera búsqueda Flutter, doble envío, DB caída/recuperada y manifiesto ausente/alterado |
| I4 | Resultados, metadatos, contadores por PID, capturas, enlaces y límites conservados en la evidencia del cierre |
| EL1/EL3 | PR #20: 18 casos conservados, RAG-019 añadido, trazabilidad y corpus sintético/autorización institucional separada |
| EL2 | PR #20 y contraste final con la línea base real anterior a H1/H2 conservada desde #14; IDs compartidos y añadidos separados |

El PR #21 preserva los commits de Williams, Jhonathan y Henry como ancestros,
además del código de Juan y Elio ya integrado. No aplica el checklist antiguo de
I1 sobre las tareas actuales. #14 contiene una entrega anterior de Elio; sus
reportes de referencia se conservan y se resuelve como sustituido por #20 y
la evaluación final, sin duplicar su implementación ni reescribir históricos.

## Evidencia de ejecución

[CI completa aprobada del PR #21](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40793128304),
head `e54edf955d5037561731362e5011064b360365fd`, checkout de PR
`71d045e76722a3513c02e856373164c6a6e9d543`. Merge publicado:
`8cdc8d1f219c800ee441a48715d0c99d7de03756`. Los tres árboles coinciden en
`0564a48ae4449215764b3ba939cd56ec9250fed5`: la evidencia corresponde a las mismas
fuentes integradas. No se confunde el checkout de CI con el head o el merge.

| Comprobación | Resultado observado |
|---|---|
| Python, PostgreSQL/pgvector y E5 reales | 285 pruebas + 55 subcasos aprobados; cero omitidas; una advertencia conocida de Starlette/TestClient |
| Herramientas de desarrollo existentes | 4 unittest aprobadas |
| Flutter 3.35.7 / Dart 3.9.2 | 32 pruebas, análisis sin incidencias y build web aprobados |
| Aceptación navegador/API/DB/modelo | Modo real aprobado; 18 comprobaciones; sin `--without-model` |
| Infraestructura | Imagen API construida y Compose validado |
| Calidad y seguridad | Ruff, formato, OpenSpec y GitGuardian aprobados |
| Evidencia descargada | ZIP SHA-256 `6bcc612eff8a72f70115ef65e360830c707501c1c6c6efd07116580e53f9c1ea`, comprobado antes de extraer |

PostgreSQL 16.12, pgvector 0.8.1, Alembic `0002_corpus_rag`; Python 3.12.15.
E5 CPU real: `intfloat/multilingual-e5-small`, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, 384 dimensiones normalizadas.

| Proceso | PID | Preparación interna | Espera del runner | Primera búsqueda interna | Cargas E5 |
|---|---:|---:|---:|---:|---:|
| API fría | 7190 | 6108,33 ms | 5304,31 ms | 126,65 ms | 1 |
| API reiniciada/recuperada | 7487 | 6488,67 ms | 6360,52 ms | 138,54 ms | 1 |
| Manifiesto ausente | 7431 | Fallo verificado | N/A | No servida | 0 |
| Manifiesto alterado | 7461 | Fallo verificado | N/A | No servida | 0 |

El doble envío produjo una sola solicitud. La caída y restauración real de la DB
mantuvieron el PID 7190 y una sola carga E5. Con modelo fallido, salud, catálogos,
listado y detalle SQL siguieron operativos; documental respondió 503 y la entrada
inválida 422. El reintento conservó la consulta original pese al borrador distinto.
El reinicio válido recuperó la cita esperada desde Flutter sin búsqueda previa.

[Resumen verificable](evidencia-s2-cierre/resumen-ci.json) ·
[Resultado completo](evidencia-s2-cierre/resultado.json) ·
[Índice y hashes de evidencia](evidencia-s2-cierre/README.md).

![Consulta documental real de S2](../img/aceptacion-s2-documentos.png)

La instrumentación existe solo en el servidor de pruebas y llama al encoder y
retriever reales. `tiempo_preparacion_ms` mide fábrica/verificación/preparación;
`espera_disponibilidad_ms` mide la espera operativa desde el runner y
`latencia_primera_busqueda_ms` mide el trabajo del retriever en el servidor.
Son magnitudes diferentes; no se presentan como horas humanas, benchmark del
equipo del usuario ni SLO de producción. La primera búsqueda no tiene demora
sembrada: la pausa de 750 ms se activa únicamente al comprobar doble envío.

## Evaluación de recuperación

La línea base de #14 se ejecutó en `81586b683d0755fe7c9d661d543d24f6697a442d`.
Se comprobó que su retriever (blob `b09bbe2103e0a6bb8feb1628a67b39c019eff2fb`)
todavía no tenía preparación ni comprobación de disponibilidad. Se conservaron
sin modificar sus reportes y dataset; se compararon con la nueva ejecución real
por IDs, con el mismo PDF, revisión E5 y firma de embeddings. Las comparaciones
cargada/vacía no detectaron incidencias ni cambios de definición de los 18 IDs.

| Grupo | Evidencia hit@5 | Citas válidas | Corpus vacío |
|---|---|---|---|
| Base anterior a H1/H2, 18 casos | 15/15 | 54/54 | 18/18 |
| Final, mismos 18 IDs | 15/15 | 54/54 | 18/18 |
| RAG-019 añadido | No aplica: sin evidencia | 3/3 distractores | 1/1 |
| Final completo, 19 casos | 15/15 | 57/57 | 19/19 |

[Comparación cargada](evidencia-s2-cierre/comparacion-pre-s2-final-cargado.md) ·
[Comparación vacía](evidencia-s2-cierre/comparacion-pre-s2-final-vacio.md).
La estabilización conserva las métricas observadas; el aumento de citas de 54 a
57 procede del caso añadido y no representa mejora de calidad del motor.

El corpus es sintético, de tres páginas y tres fragmentos. Las métricas no
acreditan calidad general ni abstención generativa. No se recibió un corpus
institucional autorizado. La dependencia permanece en el backlog del piloto.

## Cierre y continuidad

Las 17 tareas se verificaron contra sus criterios y se marcaron en el checklist.
Se consolidaron los tres deltas en `openspec/specs/` y se archivó el cambio en
[2026-10-28-sprint-02-estabilidad-consulta-documental](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/tasks.md).
El cierre conserva las especificaciones y evidencias históricas de S1/SQL.
La revisión técnica delegada reemplaza una atribución ficticia de reunión o
firmas: el usuario solicitó expresamente completar y cerrar esta fase.
La validación final de OpenSpec debe mostrar cinco specs válidas y cero cambios
activos. Los resultados funcionales citados corresponden a la ejecución anterior;
la CI del PR de cierre vuelve a comprobar el repositorio consolidado.

Generación con citas/abstención, conexión conversacional a la herramienta SQL,
corpus autorizado, OCR, Android/WhatsApp y despliegue institucional conservan su
alcance pendiente. El cierre técnico de S2 permite planificar S3 con un objetivo
y reparto nuevos; no inicia otro sprint ni acredita esas capacidades.
