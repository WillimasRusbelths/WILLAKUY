# Design

## Context

Ver `proposal.md` para motivación. La inspección inicial encontró solo carpetas con
`.gitkeep`, README e integraciones OpenSpec en main. No hay código, dependencias,
contrato o CI que conservar o reutilizar. La base compartida ahora añade contratos,
fixtures y una herramienta HTTP local; el producto todavía no está implementado.
La propuesta antigua de bootstrap
contiene otros roles y alcance y no forma parte de esta base.

La entrega es una integración pequeña entre cinco responsables, con referencia
de 30 h totales por semana. Evitar cinco proyectos autónomos. Este diseño es
necesario porque introduce API, persistencia, cliente y embeddings y sus contratos.

## Goals / Non-Goals

**Goals:** una API, una DB, un paquete RAG importable y un cliente web; contrato
definido temprano; ingestas por CLI y pruebas funcionales con muestras conocidas.
La evidencia documental debe conservar la página incluso antes de generar respuestas.

**Non-Goals:** un servicio RAG aparte, colas/workers, infraestructura de producción,
subida pública de archivos o generación conversacional en S1. No crear clases,
servicios ni modelos vacíos para sprints posteriores.

## Decisions

### 1. Un backend y rutas compatibles con el DEDS

Usar FastAPI con Python 3.12 en `tecnologia/backend/`; el módulo en
`tecnologia/rag/` se instala como paquete local mediante su manifiesto, conservando
sus áreas ingestion/chunking/embeddings/vectordb/retrieval. No introducir ajustes
manuales de sys.path. Juan/Henry coordinan empaquetado e interfaz pública antes
del código consumidor; un contrato pequeño permite pruebas aisladas.

Alternativa: API RAG independiente. Se descarta inicialmente por duplicar
despliegue, contratos y operación. LangGraph tiene lugar en el asistente posterior,
no es requisito de una operación de búsqueda de fragmentos.

Contrato inicial versionado en `docs/api/openapi.yaml`, propiedad de Juan, revisión de
Williams y Henry para sus consumidores:

| Operación | Contrato inicial |
|---|---|
| GET /api/v1/salud | 200 `{estado: disponible}` tras consultar DB; 503 con código/mensaje sin secretos si falla |
| GET /api/v1/catalogos | Catálogo mínimo de UGEL disponible para el filtro |
| GET /api/v1/plazas?ugel=&pagina=1 | `{total, pagina, tamano, plazas}`; 20 por página; solo vigentes |
| GET /api/v1/plazas/{id} | Identidad, campos públicos, estado y fuente; 404 si no existe/no público |
| GET /api/v1/documentos/buscar?q=&limite=5 | `{consulta, resultados}`; 1–5 resultados; texto, documento_id, titulo, version, pagina, fuente_url y puntuacion |

`q` se valida como texto no vacío de hasta 500 caracteres y `limite` como entero
entre 1 y 5; entrada inválida devuelve 422. Errores usan `{codigo, mensaje,
id_solicitud}`. Documentar el error recuperable 503 de embeddings/DB. La API de
evidencia es una ampliación al DEDS; no presentar puntuación como confianza factual.

### 2. Persistencia y procedencia compartidas

PostgreSQL 16 con pgvector, seleccionado por compatibilidad durante implementación,
mantiene plazas y corpus. Alembic es el único flujo de migraciones y Juan coordina
su historia; Henry acuerda esquema de documentos, fragmentos y embeddings con él
y entrega migraciones RAG en archivos propios. Juan entrega migraciones de plazas;
coordinar IDs y down_revision antes de integrar en la única historia Alembic.

Plaza mínima: ID, código, institución/UGEL, cargo, fecha de publicación, fecha de
cierre, estado y URL de fuente. Se listan VIGENTE con cierre mayor o igual al día
actual en America/Lima. Registro cerrado/vencido no se elimina y el detalle público
muestra su estado; registro no público devuelve 404. El código de la muestra se
combina con institución para evitar duplicados. La ampliación de formatos y catálogos
se especifica en un cambio posterior.

Documento: identidad, título, URL, hash del contenido, versión y marca activa.
Fragmento: documento/versión, página física desde 1, orden, texto y vector con
identidad de modelo. Reingestar igual hash evita duplicados. No mezclar versiones
ni modelos incompatibles. Los datos sintéticos de prueba no forman un catálogo público.

Alternativa: otra base vectorial. No se necesita para el primer corpus y añade
operación. Validar el tamaño del índice y recursos antes de extender la muestra.

### 3. Dos CLI de ingesta, sin rutas de administración públicas

Juan proporciona importación mínima CSV con reporte y transacción. CSV permite
probar temprano datos estructurados; Excel y cuadros completos se especifican después.
Henry proporciona CLI PDF con metadatos explícitos. Solo procesa archivos locales
seleccionados, no descarga URLs arbitrarias ni supone credenciales de DREA.

PDF: usar extracción por página y dividir sin cruzar límites de página. Conservar
metadatos en todos los fragmentos. Configurar tamaño/solapamiento dentro del máximo
del modelo; probar una página con el pasaje esperado y otra sin evidencia pertinente.
PDF inválido/sin texto no se indexa y comunica que requiere otra preparación.

Alternativa: subir archivos desde Flutter. Se pospone por añadir autenticación,
control de archivos y almacenamiento a un recorrido cuyo objetivo es consulta.

### 4. Embeddings reales y búsqueda antes de generación

Modelo inicial candidato CPU local multilingüe: `intfloat/multilingual-e5-small`.
Henry verifica ficha, licencia, recursos y contrato de consultas/pasajes; fija una
revisión reproducible y registra dimensión y normalización antes de indexar.
Si no es compatible, acuerda otro modelo con Juan y registra la decisión y el
resultado de la misma prueba; no altera el comportamiento esperado de recuperación.
Este trabajo de compatibilidad es acotado, no una selección abierta de proveedores.

Instalar bibliotecas con manifiesto y lockfile. La configuración de embeddings
usada para indexar se compara con la consulta. La búsqueda ordena similitud entre
fragmentos activos y devuelve hasta cinco con procedencia; las pruebas comprueban
que la página esperada aparece entre ellos, no solo que existen vectores.

Alternativa: embeddings de API externa. Puede estudiarse si la CPU no es viable,
pero requiere presupuesto y credenciales que el sprint no presupone. Nunca sustituir
embeddings reales por números aleatorios o un stub en producción. Un doble sirve
para unitarias; la aceptación de recuperación ejecuta el modelo real.

### 5. Flutter mínimo y contrato temprano

Williams crea un cliente Flutter web con versión fijada y lockfile, una pantalla
de plazas con filtro/detalle y una consulta de documentos. Usa la API por repositorio
de datos, con URL configurable, estados de carga/vacío/error y renderizado de
fragmentos como texto. Pruebas de widgets pueden usar dobles; la demostración
usa endpoints y DB reales y no habilita datos sintéticos por flags de producción.

Alternativa: completar primero todos los prototipos y pantallas. Se conserva el
prototipo útil y se implementa solo lo necesario para verificar el recorrido.

### 6. Entorno e integración gradual

Jonathan mantiene Compose y guía en `tecnologia/infra/`; imágenes/versiones y
comandos de migración/ingesta se documentan. Conservar la configuración fuera de
Git en `.env` ignorado. Usar `.env.example` con nombres y valores locales inocuos.
DB se mantiene en red interna; para desarrollo la API publica solo el acceso local
necesario. La exposición HTTPS institucional se diseña al preparar el piloto.

CI en la ruta estándar `.github/workflows/`, aunque el resto de infraestructura
viva en `tecnologia/infra/`. Inicialmente: OpenSpec, análisis/pruebas del backend,
integración con PostgreSQL/pgvector, análisis/pruebas Flutter y construcción mínima.
No fingir aprobación con jobs que omiten el código nuevo; acordar caché/modelo para
la prueba real de recuperación y distinguir comprobaciones locales de CI remota.

Integrar PR base, contrato/entorno/migraciones, módulos consumidores y finalmente
recorrido. Las ramas de S1 parten del commit base para compartir artefactos;
sincronizan main después de cada dependencia. Nadie cambia contratos unilateralmente.

### 7. Construcción paralela y evaluación de Elio

Contrato HTTP y `docs/api/rag-interface.md` están en la base antes de implementar
proveedores. Juan prueba su adaptador con un proveedor inyectado solo en tests;
Henry implementa `willakuy_rag.retrieval` y `buscar` sin depender de FastAPI.
Williams trabaja contra `tecnologia/infra/dev/mock_api.py` y después configura API real.
El servidor de ejemplo vive fuera del producto, escucha únicamente en loopback,
identifica todas sus respuestas como mock y nunca ejecuta embeddings/SQL.

Elio implementa casos, evaluador y reporte en `tecnologia/rag/tests/evaluation/`,
usando el mismo contrato de proveedor que el backend. Henry revisa evaluación;
no duplican el motor. Elio prueba el evaluador con dobles controlados y después
lo ejecuta con DB/modelo reales; ambos resultados quedan diferenciados.
Las fixtures identificadas de `tecnologia/rag/tests/fixtures/` incluyen PDF,
CSV y páginas conocidas. Nadie espera actualizar Overleaf ni conseguir documentos
oficiales para construir su módulo. La autorización de datos del piloto sigue pendiente.

Jonathan entrega DB en PR separado e inicia CI con herramientas ya existentes;
añade comprobaciones de cada módulo al incorporarlo. La construcción puede ser
paralela; aceptación de persistencia y del recorrido completo exige integración real.

## Risks / Trade-offs

- [30 h no bastan para pulir todo] → priorizar los dos recorridos mínimos, coordinar
  dependencias el primer día y registrar lo pendiente sin afirmar sprint terminado.
- [Modelo local consume recursos o falla descarga] → probar una muestra pequeña,
  preservar verificaciones de artefactos y registrar requisitos concretos de entorno.
- [Muestras institucionales no disponibles] → pruebas sintéticas identificadas permiten
  desarrollo; la validación con datos oficiales sigue pendiente para el piloto.
- [Conflicto de migrations/Compose/tasks] → un propietario del archivo, acuerdo de
  interfaz y PR pequeños; cada autor modifica solo su sección del checklist.
- [Confundir recuperación con respuesta respaldada] → UI de S1 muestra fragmentos;
  la evaluación de recuperación precede a generación, citas y abstención.

## Migration Plan

No hay datos de producto ni implementación anteriores que migrar; fixtures y mock
son herramientas de desarrollo. Implementar en ramas cortas,
instalar dependencias fijadas, iniciar DB/API, aplicar migraciones e ingerir muestras.
Otro integrante reproduce el procedimiento antes de aceptar. Si falla, detener solo
los servicios del proyecto; conservar datos y logs útiles. No usar eliminación de
volúmenes como solución silenciosa. Cualquier rollback de datos exige respaldo.

## Open Questions

- Fecha real de inicio y disponibilidad semanal: Elio/Jonathan completan al planificar.
- Corpus autorizado y enlaces: Elio confirma antes de usar muestras institucionales.
- Proveedor de generación y hosting del piloto: se resuelven antes de usarlos; no bloquean
  el contrato ni el recorrido local de recuperación de S1.
