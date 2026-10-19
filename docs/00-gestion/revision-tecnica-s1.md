# Revisión técnica delegada — Sprint 01

El usuario encargó a Codex completar e integrar las cinco entregas y cerrar sus
ramas después de comprobarlas. Esta revisión identifica al ejecutor real: **Codex**.
No atribuye firmas, revisiones humanas ni aprobación institucional a los integrantes.
La evidencia final de ejecución y merge se registra en el acta de cierre.

## Alcance revisado

| Entrega original | Revisión y correcciones de integración |
|---|---|
| Juan — backend | Contrato HTTP, privacidad, SQL parametrizado, vigencia America/Lima, idempotencia CSV, rollback y traducción 422/503. Se integraron las tablas RAG en la cadena Alembic y su prueba desde DB vacía. Autogenerate excluye solo las tres tablas mantenidas por Henry. |
| Henry — RAG | Hash y páginas físicas, chunks sin cruzar páginas, prefijos E5, 384 dimensiones, L2 y revisión fija. Incompatibilidad de firmas rechazada; versiones activas e históricas separadas; consultas vacías no inventan resultados. El paquete usa conexiones por operación y no requiere cerrar un pool desde FastAPI. |
| Elio — evaluación | Se verificaron los 18 casos, el PDF y su hash. El evaluador detecta metadatos/textos incompatibles y no convierte distractores en abstención. Las 30 pruebas con dobles se distinguen de los dos reportes reales, cargado y vacío. |
| Williams — Flutter | Dominio separado del adaptador HTTP y widgets, URL explícita, sin fixtures de fallback. Listado/filtro/detalle usan el mismo ID y fuente. El texto recuperado se presenta como evidencia, sin ejecutarse. Se añadieron etiquetas accesibles al fragmento y a su URL. |
| Jonathan — entorno | Workspace con un lockfile, imágenes fijadas por digest, DB persistente, migración explícita y API sin privilegios. CI exige pruebas con DB/modelo reales, Flutter y navegador. Las pruebas crean y eliminan solo bases temporales propias. |

## Compatibilidad compartida

- Interfaz preservada: `willakuy_rag.retrieval:crear_retriever`, fábrica síncrona
  y método asíncrono `buscar(consulta, limite=5)`.
- Los siete campos de evidencia mantienen el contrato. La puntuación es
  similitud, no veracidad ni una probabilidad de respuesta correcta.
- La revisión E5 `614241f622f53c4eeff9890bdc4f31cfecc418b3` está versionada;
  los artefactos se descargan con TLS y comprobaciones SHA activas.
- Backend y RAG se instalan juntos mediante `uv sync --locked --all-packages`.
  No se copian fuentes ni se modifica `sys.path`.
- PostgreSQL 16 con pgvector 0.8.1 es el entorno comprobado; las migraciones
  llegan a `0002_corpus_rag`. El downgrade documental conserva plazas y vector.
- Los datos de prueba siguen identificados como sintéticos. No se valida ni se
  publica un corpus institucional por ejecutar esta suite.

## Límites conservados

S1 recupera fragmentos; no genera respuestas. El corpus de referencia tiene un
PDF de tres páginas: sus resultados no son una medida general de calidad del
piloto. Las tres preguntas sin evidencia pueden recuperar distractores; no se
inventó un umbral de abstención. OCR, corpus oficial autorizado, generación y
despliegue institucional requieren trabajo posterior.

Las aprobaciones técnicas de los PR registran esta delegación. La autorización
del usuario para este cierre no elimina la revisión acordada para futuros cambios.
