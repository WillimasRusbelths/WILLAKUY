# Arquitectura integrada de WILLAKUY

Responsable: Juan Josué. Vista actualizada el 2026-10-27, America/Lima.
Base integrada: `75ca8a6` (S1, herramienta SQL y planificación S2).
La preparación/disponibilidad S2 de esta rama se probó con H1/H2 reales en un
snapshot temporal. H1/H2 ya están fusionados en `main` (`6eef414`/`b7d72e7`);
el backend del PR #18 todavía espera su CI e integración autorizada.
El [diseño histórico del backend S1](backend-s1.md) se conserva como registro de
la entrega inicial; el [cierre S1](../00-gestion/cierre-s1.md) acredita su integración.

## Contexto

![Contexto de WILLAKUY](../img/contexto-willakuy.svg)

[Fuente editable del contexto](../img/editables/contexto-willakuy.drawio).

La persona consulta plazas y fragmentos documentales desde la web. El operador
selecciona y verifica fuentes/autorización e importa datos mediante CLI. El sistema
enlaza fuentes oficiales en los resultados; no descarga URLs arbitrarias ni hace
scraping. Los documentos institucionales requieren autorización separada de las
fixtures sintéticas empleadas en pruebas.

## Contenedores

![Contenedores de WILLAKUY](../img/contenedores-willakuy.svg)

[Fuente editable de contenedores](../img/editables/contenedores-willakuy.drawio).

| Elemento | Responsabilidad y frontera |
|---|---|
| Flutter web, `tecnologia/app/` | Consulta HTTP, estados de carga/vacío/error y fuentes. Timeout documental de 15 s; mejoras de interacción S2 pertenecen a Williams. |
| FastAPI, `tecnologia/backend/` | Contratos, validación/errores, SQL, composición RAG y herramienta Python SQL interna. Un monolito modular. |
| Paquete `willakuy_rag`, dentro del proceso API | Extracción con páginas, fragmentación, E5 local y recuperación. Henry mantiene su ciclo interno; no es un microservicio. |
| PostgreSQL 16 + pgvector | Plazas, corpus, versiones y vectores. Una cadena Alembic: `0001_plazas` → `0002_corpus_rag`. Sin migraciones nuevas en S2. |
| Artefactos E5 en disco | Revisión/manifiesto/hashes verificados; sin descarga durante búsquedas. Cada proceso mantiene su instancia CPU. |
| CLI de importación e ingesta | Procesos operativos separados que usan los mismos paquetes/esquema. Verifican entradas y fuentes; no hay administración pública nueva. |

El workspace y `uv.lock` de la raíz fijan backend/RAG y dependencias. El entorno
reproducible vive en `tecnologia/infra/`; Compose y los runners pertenecen a
Jhonathan. Esta vista no representa un despliegue institucional ya operativo.

## Contratos y datos

[OpenAPI](../api/openapi.yaml) define seis rutas en esta rama: salud SQL,
catálogos, listado, detalle, búsqueda documental y disponibilidad documental S2.
Las cinco rutas previas conservan schemas/semántica de datos. El
[contrato RAG](../api/rag-interface.md) añade `preparar` y
`comprobar_disponibilidad` a `buscar`, con acuerdo comunicado por Juan.

Las plazas y su vigencia salen de SQL, con fecha America/Lima, filtro de registros
públicos y fuente. La [herramienta SQL interna](../api/asistente-sql-interface.md)
reutiliza esos servicios, valida operaciones cerradas y emplea sesión propia,
transacción de solo lectura y timeout local. Está deshabilitada por defecto y no
constituye un endpoint conversacional ni autentica usuarios de un canal.

RAG devuelve fragmentos con documento, hash/versión, página y URL. Corpus vacío
es éxito vacío; fallo de DB/modelo es error seguro. El texto del PDF es dato,
incluido contenido adversarial: no se ejecuta. Recuperación no implica generación
ni demuestra vigencia normativa de un documento.

## Ciclo documental de S2 en esta rama

1. Lifespan crea el Engine SQL e inicia una tarea por proceso, sin esperar pesos
   para habilitar SQL. La fábrica/importación se ejecuta fuera del event loop.
2. La tarea pasa de `preparando` a `listo` tras `preparar()`, o a `fallido` sin
   publicar un proveedor parcial. Una búsqueda no carga ni reintenta la fábrica.
3. Disponibilidad exige modelo preparado y una comprobación pública del
   almacenamiento en cada llamada. Corpus vacío permite 200. Preparación, fallo
   o almacenamiento incompatible producen 503. Validación inválida conserva 422.
4. DB puede recuperarse sin recargar E5. Fallo de modelo exige corregir artefactos
   o configuración y reiniciar. `/salud` sigue midiendo SQL independientemente.
5. Cierre pasa a `cerrando`, rechaza nuevos trabajos y observa la tarea antes de
   liberar el Engine. Un hilo bloqueado no se cancela por cancelar su await;
   el runner operativo conserva la terminación de proceso con espera acotada.

El motor S1 de la base histórica no ofrecía los métodos H1/H2; Henry los publicó
en los PR #15/#16, ya fusionados. La combinación temporal previa se comprobó con
PostgreSQL 16/pgvector y E5 reales: 264 pruebas y 45 subcasos aprobados. Las pruebas con
proveedores controlados siguen distinguiéndose de esa integración real temporal.

## Límites y comprobaciones

Generación LLM, grafo/conversación SQL, OCR, WhatsApp, Android y despliegue del
piloto requieren cambios posteriores; no aparecen como contenedores implementados.
Corpus institucional, autorización y actualización de Overleaf siguen pendientes.

Los diagramas SVG y sus fuentes `.drawio` comparten nombres y se actualizan juntos.
XML, rutas relativas y render local comprobados. SVG y editables están publicados
en el [PR #18](https://github.com/WillimasRusbelths/WILLAKUY/pull/18) y se verificó
su contenido mediante el conector GitHub. El navegador sin sesión recibió 404;
la visualización remota autenticada sigue pendiente. Evidencia de esta rama y
bloqueos: [entrega S2 de Juan](../00-gestion/entrega-juan-s2.md).
