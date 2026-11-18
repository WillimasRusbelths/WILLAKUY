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

> Ejecutado el 2026-11-18 con `python -m tecnologia.infra.acceptance_corpus`. Nota: en el inventario, `plazas-sinteticas` reutiliza el PDF de `convocatoria-sintetica` (el CSV no es extraíble con `willakuy-rag extraer`), por eso ambas filas comparten sha256.

```json
{
  "escenarios": {
    "manifiesto_valido": {
      "ok": true,
      "manifiesto": "C:\\Users\\Jhonatan\\.cache\\willakuy\\e5\\willakuy-model.json",
      "model_id": "intfloat/multilingual-e5-small",
      "dimension": 384
    },
    "inventario": {
      "ok": true,
      "filas": [
        {
          "documento_id": "convocatoria-sintetica",
          "titulo": "Convocatoria SintÃƒÂ©tica DREA",
          "fuente_url": "https://example.drea.gob.pe/convocatoria-sintetica",
          "archivo_local": "tecnologia\\rag\\tests\\fixtures\\convocatoria-sintetica.pdf",
          "sha256": "504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110",
          "paginas": 3
        },
        {
          "documento_id": "plazas-sinteticas",
          "titulo": "Plazas SintÃƒÂ©ticas DREA",
          "fuente_url": "https://example.drea.gob.pe/doc-b",
          "archivo_local": "tecnologia\\rag\\tests\\fixtures\\convocatoria-sintetica.pdf",
          "sha256": "504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110",
          "paginas": 3
        }
      ]
    },
    "ingesta_version_antigua": {
      "ok": true,
      "estado_primera_ingesta": "indexado",
      "paginas": 3
    },
    "ingesta_version_actual": {
      "ok": true,
      "estado_segunda_ingesta": "existente"
    },
    "ingesta_segundo_documento": {
      "ok": true,
      "estado_doc_b": "indexado"
    },
    "busqueda_retorna_resultados": {
      "ok": true,
      "total_resultados": 3,
      "primero": {
        "documento_id": "convocatoria-sintetica",
        "titulo": "Convocatoria SintÃƒÂ©tica DREA",
        "version": "504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110",
        "pagina": 2,
        "texto": "DOCUMENTO SINTETICO: Requisitos de demostracion.\nPara postular se requiere el formulario DEMO-A y una copia del diploma.\nLos documentos se presentan en la mesa de partes de prueba.",
        "fuente_url": "https://example.drea.gob.pe/convocatoria-sintetica",
        "puntuacion": 0.8610132419459094
      }
    },
    "corpus_vacio_antes_de_ingestar": {
      "ok": true,
      "corpus_vacio_ok": true
    }
  },
  "cierra_s5_i1": true,
  "migraciones": "ok"
}
```

## I2 · Corpus de Elio con Flutter

La primera ejecución de I1 reutilizó un PDF. Para verificar dos temas y el
reemplazo de versión se usan los inventarios base, revisión y auxiliar de
[EL1](../01-analisis-de-sistema/05-corpus-documental.md), con distintos archivos
y hashes. La aceptación instala el lote en una base temporal y contrasta los
cinco casos con la API real y Flutter.

Con la base de pruebas y el manifiesto E5 preparados, compilar Flutter con
`API_BASE_URL=http://127.0.0.1:8000` e instalar Chromium de Playwright.

```bash
uv run --no-sync python -m tecnologia.infra.acceptance_corpus_flutter
```

El reporte y las capturas quedan en `.artifacts/s5/corpus-flutter/`. Cada caso
comprueba el fragmento esperado, los hashes y corpus excluidos, y la URL que
abre el navegador. Se incluye una búsqueda vacía antes de cargar el lote
principal. La revisión conjunta se registra en EL2.
