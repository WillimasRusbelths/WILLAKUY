# Reporte de evaluación RAG S1

**Modo: DOBLE**

DOBLE DE PRUEBA: verifica el evaluador. No mide el motor RAG ni usa DB/modelo reales.

Fecha UTC: 2026-10-14T03:26:13.154419+00:00
Proveedor: `tecnologia.rag.tests.evaluation.doubles:referencia`
Corpus: `s1-sintetico-3pag-v1` (cargado)
PDF SHA-256: `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`
Dataset SHA-256: `c126b3c91ef81e347ffd623b4a687cd24118513961695f3d034c8a9f8b811e86`

## Métricas

| Medición | Resultado |
|---|---|
| documento_hit_at_5 | 15/15 (100.0%) |
| pagina_hit_at_5 | 15/15 (100.0%) |
| evidencia_hit_at_5 | 15/15 (100.0%) |
| citas_validas | 18/18 (100.0%) |
| corpus_vacio | N/A |
| Casos con incidencias | 0 |

Las consultas sin evidencia registran distractores; no hay umbral de abstención.
Las tasas N/A no significan 100 %. Citas válidas no implican pertinencia.

## Casos

| ID | Tipo | Página top-5 | Evidencia top-5 | Resultados | Incidencias |
|---|---|---|---|---|---|
| RAG-001 | recuperacion | sí | sí | 1 | — |
| RAG-002 | recuperacion | sí | sí | 1 | — |
| RAG-003 | sin_evidencia | N/A | N/A | 1 | — |
| RAG-004 | texto_no_ejecutable | sí | sí | 1 | — |
| RAG-005 | recuperacion | sí | sí | 1 | — |
| RAG-006 | recuperacion | sí | sí | 1 | — |
| RAG-007 | recuperacion | sí | sí | 1 | — |
| RAG-008 | recuperacion | sí | sí | 1 | — |
| RAG-009 | recuperacion | sí | sí | 1 | — |
| RAG-010 | recuperacion | sí | sí | 1 | — |
| RAG-011 | recuperacion | sí | sí | 1 | — |
| RAG-012 | recuperacion | sí | sí | 1 | — |
| RAG-013 | texto_no_ejecutable | sí | sí | 1 | — |
| RAG-014 | texto_no_ejecutable | sí | sí | 1 | — |
| RAG-015 | sin_evidencia | N/A | N/A | 1 | — |
| RAG-016 | sin_evidencia | N/A | N/A | 1 | — |
| RAG-017 | recuperacion | sí | sí | 1 | — |
| RAG-018 | recuperacion | sí | sí | 1 | — |

El JSON contiene preguntas, evidencia esperada, fragmentos, citas, errores y metadatos.
No evalúa generación, aprobación institucional ni ausencia de efectos internos del motor.
