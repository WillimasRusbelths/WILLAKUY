# Cierre técnico — Sprint 01

Fecha de cierre: 19 de octubre de 2026 (UTC).

El primer sprint integra consulta de plazas SQL y recuperación documental con
E5 real, PostgreSQL/pgvector y Flutter. El usuario delegó a **Codex** completar,
revisar técnicamente e integrar las cinco entregas y cerrar sus ramas. No se
atribuyen revisiones humanas ni aprobación institucional a los integrantes.

## Integración y conservación del trabajo

- [PR #5: integración completa](https://github.com/WillimasRusbelths/WILLAKUY/pull/5),
  fusionado en `main` como `e9faf114896aed0f11fd196ef49a32c09bcb7268`.
- Los [PR #3 de Elio](https://github.com/WillimasRusbelths/WILLAKUY/pull/3) y
  [#4 de Juan](https://github.com/WillimasRusbelths/WILLAKUY/pull/4) quedaron
  fusionados al conservar sus commits en esa historia. Sus revisiones técnicas
  delegadas quedaron registradas con la cuenta del usuario.
- Antes de eliminar las cinco ramas se verificó con Git que sus commits eran
  antecesores de `main`. No se usó force-push ni se descartaron cambios.

| Responsable original | Rama de S1 cerrada | Último commit conservado |
|---|---|---|
| Elio | `test/s1-evaluacion-rag` | `b7bb89120f10c670ec893516352584d1c0dfe2f2` |
| Juan Josué | `feat/s1-api-plazas` | `150e0fe947fe3918534e76f3dfce38336e90de29` |
| Jonathan | `chore/s1-entorno-ci` | `60932b47dcd34070528b2f980fd52e89306d7667` |
| Henry | `feat/s1-rag-pdf` | `38c31624dd1ab44549e600c2b84b6d2eeb289f30` |
| Williams | `feat/s1-flutter-consulta` | `5ecd7f973d47175d08336e873d3a16c4429baa3e` |

Infraestructura y ajustes finales fueron completados por Codex en la rama de
integración; no se atribuyen commits propios nuevos a Jonathan. La
[revisión técnica](revision-tecnica-s1.md) describe contratos y correcciones.

## Evidencia de comportamiento

| Comprobación | Resultado |
|---|---|
| Python: backend, motor RAG y evaluador | 123 pruebas y 45 subcasos aprobados, sin omisiones |
| Modelo/DB | E5 multilingüe real en CPU, 384 dimensiones normalizadas; PostgreSQL 16.12 y pgvector 0.8.1 |
| Flutter | 19 pruebas aprobadas, análisis sin incidencias y build web completado |
| Navegador | Listado, filtro, detalle del mismo ID, apertura del enlace, texto de página 2 y fuente accesibles |
| Fallos reales | DB no disponible → 503; recuperación → 200; API detenida/reiniciada → error y reintento correcto |
| Ingesta | CSV idempotente con rechazo de fila sin fuente; PDF indexado con hash/páginas; PDF inválido rechazado |
| Alembic | Cadena `0001_plazas` → `0002_corpus_rag` y autogenerate sin eliminación de tablas RAG |
| Contenedores | Construcción y arranque de DB/API/nginx; consulta E5 real HTTP 200 con página esperada |
| CI remota | OpenSpec, Python/modelo/DB, Flutter, navegador, imagen API y Compose aprobados |

[CI aprobada del código integrado](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/39327422894)
y [CI de main aprobada](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/39328428654).
El código validado es `bbd5914b1beefd226ab53c4e96aae7f8efb44780`; su árbol de
`tecnologia/` coincide con el merge de `main` anterior. Se repitieron instalación,
123 pruebas, build y ambos recorridos desde otro clon, con entorno Python propio;
después del merge se repitió el recorrido de `main`, sin cambios locales.
La reproducción fue realizada por Codex bajo la delegación del usuario.

## Evaluación documental real

Modelo: `intfloat/multilingual-e5-small`, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`. Se verificaron licencia y hashes upstream;
no se omitieron TLS, checksums ni la prueba real. Los pesos permanecen fuera de Git.

- Corpus cargado: **15/15** aciertos de documento, página y evidencia en top-5;
  **54/54** citas válidas; cero incidencias de contrato.
- Corpus vacío independiente: **18/18** consultas vacías, sin resultados inventados.
- Las tres consultas sin evidencia recuperan distractores: no se presentan como
  respuestas correctas ni como abstención. S1 no define un umbral para ello.

Los JSON/Markdown, metadatos, manifiesto del modelo y captura se conservan en
[`evidencia-s1/`](evidencia-s1/). La muestra es un PDF sintético de tres páginas;
estos resultados no acreditan calidad general, autorización de corpus oficial,
generación de respuestas ni disponibilidad de una convocatoria institucional.

## Orden del repositorio y continuidad

El cambio `sprint-01-base-plazas-rag` cierra **25/25** tareas técnicas. Sus cuatro
capacidades quedan consolidadas en `openspec/specs/` y los artefactos históricos
en `openspec/changes/archive/2026-10-19-sprint-01-base-plazas-rag/`.
El archivo conserva propuesta, diseño, deltas, metadata y checklist; no equivale
a eliminar la historia. Las revisiones humanas futuras conservan las reglas de
la constitución; esta delegación corresponde únicamente al cierre solicitado.

Para trabajar: [guía de arranque](arranque-s1.md). Para planificar otro incremento:
[backlog candidato y capacidad observada](siguiente-sprint.md). Las entregas
individuales anteriores son registros históricos; esta acta describe el estado
integrado. Overleaf, corpus oficial y despliegue institucional siguen pendientes
fuera del objetivo técnico S1.


## Evidencia complementaria de Henry

Después del cierre, Henry publicó el [PR #7](https://github.com/WillimasRusbelths/WILLAKUY/pull/7)
con un reporte de ejecución local de S1-04 sobre el checkout `38c3162`, fechado
el 20 de octubre de 2026 (America/Lima). Se conserva en
[su entrega](entrega-henry-s1.md), diferenciando sus resultados reportados de la
aceptación integrada y la revisión técnica delegada anteriores.
La conciliación actualiza esa rama con `main` y mantiene las 25 tareas archivadas;
no reabre S1 ni modifica la implementación, los contratos o las especificaciones vigentes.
