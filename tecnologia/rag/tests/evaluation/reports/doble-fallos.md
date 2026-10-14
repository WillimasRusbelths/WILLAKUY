# Reporte de evaluación RAG S1

**Modo: DOBLE**

DOBLE DE PRUEBA: verifica el evaluador. No mide el motor RAG ni usa DB/modelo reales.

Fecha UTC: 2026-10-14T03:26:14.470698+00:00
Proveedor: `tecnologia.rag.tests.evaluation.doubles:fallos`
Corpus: `s1-sintetico-3pag-v1` (cargado)
PDF SHA-256: `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`
Dataset SHA-256: `c126b3c91ef81e347ffd623b4a687cd24118513961695f3d034c8a9f8b811e86`

## Métricas

| Medición | Resultado |
|---|---|
| documento_hit_at_5 | 12/15 (80.0%) |
| pagina_hit_at_5 | 0/15 (0.0%) |
| evidencia_hit_at_5 | 0/15 (0.0%) |
| citas_validas | 14/18 (77.8%) |
| corpus_vacio | N/A |
| Casos con incidencias | 16 |

Las consultas sin evidencia registran distractores; no hay umbral de abstención.
Las tasas N/A no significan 100 %. Citas válidas no implican pertinencia.

## Casos

| ID | Tipo | Página top-5 | Evidencia top-5 | Resultados | Incidencias |
|---|---|---|---|---|---|
| RAG-001 | recuperacion | no | no | 1 | incompatible_version |
| RAG-002 | recuperacion | no | no | 1 | pagina_inexistente |
| RAG-003 | sin_evidencia | N/A | N/A | 1 | incompatible_fuente_url |
| RAG-004 | texto_no_ejecutable | no | no | 1 | falta_titulo |
| RAG-005 | recuperacion | no | no | 1 | — |
| RAG-006 | recuperacion | no | no | 1 | — |
| RAG-007 | recuperacion | no | no | 1 | — |
| RAG-008 | recuperacion | no | no | 1 | — |
| RAG-009 | recuperacion | no | no | 1 | — |
| RAG-010 | recuperacion | no | no | 1 | — |
| RAG-011 | recuperacion | no | no | 1 | — |
| RAG-012 | recuperacion | no | no | 1 | — |
| RAG-013 | texto_no_ejecutable | no | no | 1 | — |
| RAG-014 | texto_no_ejecutable | no | no | 1 | — |
| RAG-015 | sin_evidencia | N/A | N/A | 1 | — |
| RAG-016 | sin_evidencia | N/A | N/A | 1 | — |
| RAG-017 | recuperacion | no | no | 1 | — |
| RAG-018 | recuperacion | no | no | 1 | — |

El JSON contiene preguntas, evidencia esperada, fragmentos, citas, errores y metadatos.
No evalúa generación, aprobación institucional ni ausencia de efectos internos del motor.
