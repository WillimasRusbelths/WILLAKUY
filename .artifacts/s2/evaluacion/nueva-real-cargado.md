# Reporte de evaluación RAG S1

**Modo: REAL**

Ejecución del proveedor declarado real; conservar evidencia de ingesta/DB/modelo. No equivale a revisión humana.

Fecha UTC: 2026-10-28T18:41:57.220261+00:00
Proveedor: `willakuy_rag.retrieval:crear_retriever`
Corpus: `s1-sintetico-3pag-v1` (cargado)
PDF SHA-256: `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`
Dataset SHA-256: `09e5e06f54a4f892a344fef8080f9ced1d57be87ed0c997de9b5a4994dd1bc4c`

## Métricas

| Medición | Resultado |
|---|---|
| documento_hit_at_5 | 15/15 (100.0%) |
| pagina_hit_at_5 | 15/15 (100.0%) |
| evidencia_hit_at_5 | 15/15 (100.0%) |
| citas_validas | 57/57 (100.0%) |
| corpus_vacio | N/A |
| Casos con incidencias | 0 |

Las consultas sin evidencia registran distractores; no hay umbral de abstención.
Las tasas N/A no significan 100 %. Citas válidas no implican pertinencia.

## Casos

| ID | Tipo | Página top-5 | Evidencia top-5 | Resultados | Incidencias |
|---|---|---|---|---|---|
| RAG-001 | recuperacion | sí | sí | 3 | — |
| RAG-002 | recuperacion | sí | sí | 3 | — |
| RAG-003 | sin_evidencia | N/A | N/A | 3 | — |
| RAG-004 | texto_no_ejecutable | sí | sí | 3 | — |
| RAG-005 | recuperacion | sí | sí | 3 | — |
| RAG-006 | recuperacion | sí | sí | 3 | — |
| RAG-007 | recuperacion | sí | sí | 3 | — |
| RAG-008 | recuperacion | sí | sí | 3 | — |
| RAG-009 | recuperacion | sí | sí | 3 | — |
| RAG-010 | recuperacion | sí | sí | 3 | — |
| RAG-011 | recuperacion | sí | sí | 3 | — |
| RAG-012 | recuperacion | sí | sí | 3 | — |
| RAG-013 | texto_no_ejecutable | sí | sí | 3 | — |
| RAG-014 | texto_no_ejecutable | sí | sí | 3 | — |
| RAG-015 | sin_evidencia | N/A | N/A | 3 | — |
| RAG-016 | sin_evidencia | N/A | N/A | 3 | — |
| RAG-017 | recuperacion | sí | sí | 3 | — |
| RAG-018 | recuperacion | sí | sí | 3 | — |
| RAG-019 | sin_evidencia | N/A | N/A | 3 | — |

El JSON contiene preguntas, evidencia esperada, fragmentos, citas, errores y metadatos.
No evalúa generación, aprobación institucional ni ausencia de efectos internos del motor.
