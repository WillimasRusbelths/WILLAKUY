# Ejecución — Sprint 5

## I1 — Entorno aislado corpus documental

**Responsable:** Jhonatan Conde Taquiri  
**Rama:** `chore/s5-i1-entorno-corpus`  
**Criterio de cierre:** `cierra_s5_i1: true` en `.artifacts/s5/corpus/resultado.json`

### Requisitos previos

| Componente | Verificación |
|---|---|
| Docker Desktop activo | `docker info` sin error |
| Contenedor `willakuy-pg16` corriendo | `docker start willakuy-pg16` |
| E5 descargado | `willakuy-model.json` en destino |
| `.venv` activo | `(.venv)` en el prompt |

### Variables de entorno

```powershell
$env:WILLAKUY_TEST_ADMIN_URL = "postgresql+psycopg://postgres:willakuy@127.0.0.1:55432/postgres"
$env:RAG_MODEL_MANIFEST      = "C:\Users\Jhonatan\.cache\willakuy\e5\willakuy-model.json"
```

### Descarga del modelo E5 (una sola vez)

```powershell
willakuy-rag descargar-modelo --destino "$HOME\.cache\willakuy\e5"
# Salida esperada: {"manifiesto": "...\willakuy-model.json"}
```

Revisión SHA-256 del manifiesto descargado (revision = `614241f622f53c4eeff9890bdc4f31cfecc418b3`, dimension = 384).

### Ejecución del runner

```powershell
cd "C:\Users\Jhonatan\Documents\Servicio social\WILLAKUY"
.\.venv\Scripts\Activate.ps1
$env:WILLAKUY_TEST_ADMIN_URL = "postgresql+psycopg://postgres:willakuy@127.0.0.1:55432/postgres"
$env:RAG_MODEL_MANIFEST      = "C:\Users\Jhonatan\.cache\willakuy\e5\willakuy-model.json"
python -m tecnologia.infra.acceptance_corpus
```

### Inventario del corpus de prueba

| documento_id | título | fuente (URL) | archivo local | tipo |
|---|---|---|---|---|
| `convocatoria-sintetica` | Convocatoria Sintética DREA | https://example.drea.gob.pe/convocatoria-sintetica | `tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf` | PDF sintético |
| `plazas-sinteticas` | Plazas Sintéticas DREA | https://example.drea.gob.pe/plazas-sinteticas | `tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf` | PDF sintético (reutilizado, ID distinto) |

> Los PDFs sintéticos fueron provistos por Elio (EL1). El formato del inventario fue coordinado con Juan (J1).

### Escenarios de aceptación

| # | nombre | descripción |
|---|---|---|
| 1 | `manifiesto_valido` | manifiesto E5 existe, dimension=384 |
| 2 | `inventario` | sha256 estable por documento |
| 3 | `ingesta_version_antigua` | primera ingesta → estado `indexado` |
| 4 | `ingesta_version_actual` | segunda ingesta (mismo sha256) → estado `existente` |
| 5 | `ingesta_segundo_documento` | segundo doc (tema distinto) indexado |
| 6 | `busqueda_retorna_resultados` | búsqueda semántica retorna ≥1 fragmento |
| 7 | `corpus_vacio_antes_de_ingestar` | corpus nuevo retorna `[]` |

### Resultado real

> _Completar después de ejecutar el runner._

```json
// pegar aquí el contenido de .artifacts/s5/corpus/resultado.json
```
