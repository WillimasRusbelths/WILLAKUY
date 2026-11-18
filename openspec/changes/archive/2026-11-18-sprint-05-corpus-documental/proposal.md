## Why

El piloto necesita comprobar que la búsqueda distingue resultados de varios
documentos y muestra la fuente correcta. La recuperación de main permite
avanzar con un corpus sintético mientras se revisa la entrega del Sprint 4.

## What Changes

- Definir un inventario mínimo para registrar procedencia y autorización.
- Preparar y verificar un lote pequeño de PDF con texto extraíble y dos
  versiones de un documento. Reutilizar la ingesta manual y la recuperación.
- Mostrar la identidad y la versión del documento junto a la página y el
  enlace de cada resultado en Flutter.
- Medir recuperación, separación de corpus y vigencia de versiones con E5 y
  PostgreSQL. Aceptar documentos institucionales cuando exista autorización.

## Capabilities

### Modified Capabilities

- `recuperacion-documental` — evidencia trazable en un corpus con varios documentos.
- `cliente-consulta` — identificación de la fuente y versión en los fragmentos.

## Impact

RAG, evaluación, Flutter y entorno de aceptación. El incremento parte de
main y usa la búsqueda documental disponible. No exige cambios de API,
Ollama, OCR, migración de esquema, descarga automática de documentos
ni un despliegue institucional.
