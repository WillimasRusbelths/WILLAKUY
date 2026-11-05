# Arquitectura integrada de WILLAKUY

Responsable: Juan Josué. Vista actualizada el 2026-11-04, America/Lima.
Base integrada: `4bc2625` (S1, herramienta SQL y preparación/disponibilidad S2).
H1/H2 están fusionados en `main` (`6eef414`/`b7d72e7`); el backend y sus contratos
se integraron con autorización de Juan mediante el
[PR #18](https://github.com/WillimasRusbelths/WILLAKUY/pull/18), tras aprobar su CI.
S2 se completó mediante el PR #21 y su cierre técnico delegado a Codex.
El [acta vigente](../00-gestion/cierre-s2.md) registra integración, 17 tareas y límites.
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

[OpenAPI](../api/openapi.yaml) conserva las seis rutas de la base `main`: salud SQL,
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

## Construcción S3 en esta rama

J2 añade el POST `/api/v1/documentos/responder` y su séptimo contrato HTTP con
validación, errores, cupo/plazo y CORS; no está integrado en `main` ni conectado
todavía a H1/H2. El backend recupera evidencia mediante el proveedor preparado S2,
deduplica y mantiene su mapa de fuentes. El adaptador de servicio de respuesta
recibe copias de ese contexto; toda salida se valida contra el mapa original.
Sin servicio, conserva abstención para corpus vacío y 503 con fuentes si hay evidencia.

La fábrica inyectable de `create_app` es una frontera de composición local del
backend pendiente de conciliar con la interfaz pública de Henry. No se atribuye
al paquete RAG un símbolo Python inexistente ni se implementan allí prompts o LLM.
El servicio real/perfil, el transporte y los presupuestos internos siguen pendientes
de H1/H2/H3. Los diagramas conservan la arquitectura integrada S2: no muestran un
generador ni un despliegue S3 ficticios. No se modifica su geometría ni sus fuentes.

El cierre espera el trabajo iniciado antes de cerrar el adaptador y liberar el
Engine. Tras timeout HTTP o cancelación, la recuperación tardía sigue observada,
retiene el cupo y no inicia inferencia nueva. Pruebas y límites en la
[entrega S3 de Juan](../00-gestion/entrega-juan-s3.md).

## Ciclo documental de S2 integrado en main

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
en los PR #15/#16, ya fusionados. La
[CI final del PR #18](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40543592695)
aprobó 279 pruebas Python y 45 subcasos con PostgreSQL 16/pgvector y E5 reales,
19 pruebas Flutter y aceptación con navegador, además de imagen API y Compose.
Corresponde al commit `65d1a2d` previo al merge, no a una nueva ejecución del
commit `4bc2625`. La combinación temporal anterior de 264 pruebas y las pruebas
con proveedores controlados mantienen su procedencia en la evidencia de entrega.

El runner espera disponibilidad documental antes de la primera búsqueda y tras
reinicio, con límite configurable de 120 s. Registra la espera separada de la
latencia de búsqueda, sin precalentar consultas ni ampliar el timeout de Flutter.
El ajuste puntual solicitado por Juan no cierra las tareas I2/I3 de Jhonathan.

## Límites y comprobaciones

Generación LLM, grafo/conversación SQL, OCR, WhatsApp, Android y despliegue del
piloto requieren cambios posteriores; no aparecen como contenedores implementados.
Corpus institucional, autorización y actualización de Overleaf siguen pendientes.

Los diagramas SVG y sus fuentes `.drawio` comparten nombres y se actualizan juntos.
XML, rutas relativas y render local comprobados. SVG y editables están publicados
en el [PR #18](https://github.com/WillimasRusbelths/WILLAKUY/pull/18) y se verificó
su contenido mediante el conector GitHub. El navegador sin sesión recibió 404;
posteriormente Juan confirmó el 2026-10-28 que ambos diagramas y sus editables
funcionan en su sesión de GitHub. Evidencia de la entrega
integrada y pendientes: [entrega S2 de Juan](../00-gestion/entrega-juan-s2.md).

El 2026-10-28 se volvió a comprobar el acceso autenticado a los cuatro archivos
integrados y se actualizó localmente la leyenda de S2 en ambas parejas SVG/editable.
Los dos renders locales son legibles y los textos de imagen/fuente coinciden.
La confirmación de Juan corresponde a la versión publicada en `main`. La corrección
local de leyendas está pendiente de publicación y comprobación de su render actualizado.
