# Alcance de trabajo del MVP1 con RAG

## Base y cambio

El DEDS Overleaf v0.1 define plazas, asistente, Flutter y operación. La decisión
posterior del usuario incorpora RAG al MVP1.
Queda pendiente actualizar la exclusión de RAG de §§1.2 y 10.3 y los requisitos,
arquitectura, datos, evaluación y trazabilidad afectados en Overleaf. Esa tarea
documental posterior no bloquea el desarrollo técnico. Este archivo registra la base del repo;
no afirma que el PDF adjunto ya fue modificado ni que DREA aprobó el cambio.

## Entregas obligatorias

- Importación verificada de cuadros de plazas, listado, filtros y detalle con fuente.
- Reglas de vigencia basadas en registros estructurados de PostgreSQL.
- Asistente acotado a plazas, respuestas fijas y modo degradado, evaluado con evidencia.
- RAG documental: ingesta manual, extracción con páginas, fragmentación, embeddings,
  recuperación y respuestas con citas que permitan comprobar su respaldo.
- Web Flutter que permita probar plazas y consulta documental.
- Pruebas, despliegue reproducible, respaldo/restauración, manual y piloto.

Android, WhatsApp, búsqueda libre, refinamiento y caché conservan la prioridad
Debería del DEDS. Se priorizan y revisan explícitamente con el equipo; cualquier recorte
se registra con Elio y los responsables. RAG no se elimina para recuperar capacidad
sin una nueva decisión expresa de alcance.

## Primer corpus RAG propuesto

PDFs oficiales con texto extraíble relativos a convocatorias y prácticas de las
instituciones del piloto. El equipo verifica autorización, URL, título, fecha y
contexto antes de usar muestras institucionales. El repositorio incluye un PDF
sintético con casos de evaluación para empezar sin esperar esa selección.
El primer sprint usa un PDF y un cuadro pequeños,
sin prometer cubrir todo el acervo. Las pruebas usan material sintético identificado
o muestras cuya inclusión esté autorizada.

No se presupone OCR, scraping, descarga de URLs arbitrarias, interpretación jurídica,
acervo general de resoluciones ni extracción fiable de plazas desde tablas PDF.
Las plazas se alimentan mediante importación estructurada verificada. Ampliar el
corpus o incluir escaneados requiere especificación y estimación propias.

## Separación de respuestas

Una pregunta sobre plazas utiliza el servicio de plazas y SQL; el LLM interpreta
la intención y los filtros, pero no crea puestos, fechas ni enlaces.
Una pregunta sobre contenido documental recupera evidencia y genera una respuesta
acotada con citas. Una consulta mixta debe identificar qué resultados vienen de SQL
y qué afirmaciones están respaldadas por documentos.

El RAG conserva identidad del documento, hash/versión, página, fragmento y fuente.
No afirma que un documento está vigente solo por haberlo recuperado. Ante evidencia
insuficiente se abstiene; ante indisponibilidad del LLM muestra las fuentes recuperadas
y explica que la generación no está disponible.

## Calidad y decisiones a cerrar

Mantener los indicadores I1–I6 del DEDS para el asistente de plazas; no describirlos
como una evaluación suficiente del RAG. Elio prepara casos/evaluador y coordina
con Henry; la revisión conjunta se realiza al cierre semanal con apoyo de Codex.
Añaden preguntas con evidencia esperada,
preguntas sin respuesta, versiones contradictorias y contenido malicioso incrustado.
Medirán recuperación de la página esperada, respaldo de afirmaciones, citas correctas,
abstención, privacidad, costo y latencia. Las metas se fijan tras la línea base,
antes de aceptar generación RAG.

Henry y Juan seleccionan un modelo de embeddings multilingüe y registran versión,
dimensión, checksum/revisión de artefactos cuando aplique y modo de ejecución.
Jonathan comprueba los recursos y presupuesto. Preferir un prototipo CPU local
reproducible para el primer sprint si cumple las pruebas; no usar embeddings ficticios
en producción ni exigir una clave del LLM para probar recuperación.

El proveedor LLM, el corpus final, la aprobación de Firebase, la infraestructura
piloto y los acuerdos DREA siguen pendientes de confirmación. Se registran como
dependencias concretas, no como capacidades que el repositorio ya ofrece.
