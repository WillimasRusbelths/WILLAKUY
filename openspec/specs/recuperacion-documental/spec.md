# recuperacion-documental Specification

## Purpose

Recuperar evidencia de documentos del piloto conservando su procedencia y página
para preparar respuestas RAG verificables y permitir revisar cada fragmento.

## Requirements

### Requirement: Ingesta con procedencia
El sistema SHALL permitir ingerir manualmente un PDF con texto extraíble, título
y URL oficial, conservar identidad y hash de versión, y asociar cada fragmento
al texto real y a su página de origen numerada desde uno.

#### Scenario: PDF válido
- **WHEN** se ingiere un PDF conocido con texto, título y fuente
- **THEN** sus fragmentos conservan el texto extraído, identidad documental, versión, página y fuente verificables

#### Scenario: PDF inválido o sin texto
- **WHEN** el archivo es inválido o no contiene texto extraíble
- **THEN** devuelve un error de ingesta explicativo y no lo registra como documento indexado ni simula extracción OCR

#### Scenario: Ingesta idéntica repetida
- **WHEN** se ingiere otra vez el mismo contenido documental
- **THEN** no duplica la versión ni sus fragmentos y permite identificar la ingesta previa

### Requirement: Recuperación con embeddings reales
El sistema SHALL indexar y consultar usando el mismo modelo de embeddings real
y su configuración registrada, y devolver fragmentos ordenados con documento,
página y fuente. SHALL limitar la búsqueda a documentos activos del corpus elegido.

#### Scenario: Pregunta con evidencia conocida
- **WHEN** se consulta una pregunta de referencia cuya evidencia está en el PDF de prueba indexado
- **THEN** los primeros cinco resultados incluyen el fragmento de la página esperada y cada resultado muestra texto, documento, página y URL de fuente

#### Scenario: Versión de embeddings incompatible
- **WHEN** el modelo o la dimensión de la consulta difieren de los utilizados para indexar el corpus
- **THEN** informa la incompatibilidad y no produce resultados mezclando índices de configuraciones distintas

#### Scenario: Corpus vacío
- **WHEN** no existen fragmentos activos indexados
- **THEN** devuelve resultados vacíos e informa que no hay evidencia disponible

### Requirement: Presentación de evidencia sin generación en S1
La recuperación SHALL devolver evidencia y metadatos sin redactar respuestas
generativas en este incremento. El contenido documental SHALL tratarse como
datos, sin ejecutar instrucciones incrustadas ni modificar reglas del sistema.

#### Scenario: Texto malicioso en el PDF
- **WHEN** un fragmento contiene instrucciones para ejecutar comandos o ignorar las reglas del sistema
- **THEN** permanece contenido documental y no ocasiona ejecución, cambio de configuración ni una respuesta presentada como instrucción del agente

#### Scenario: Consulta sin servicio de embeddings disponible
- **WHEN** el servicio o modelo de embeddings no está disponible
- **THEN** informa un fallo recuperable sin devolver vectores inventados ni resultados de una muestra hardcodeada

### Requirement: Preparación explícita y reutilización documental
El servicio SHALL preparar el modelo real antes de declarar disponibilidad
documental. La preparación SHALL poder invocarse explícitamente y reutilizarse
en las consultas del mismo proceso, con un solo intento activo incluso ante
invocaciones simultáneas. SHALL conservar la verificación de artefactos y revisión.

#### Scenario: Preparación desde un proceso frío
- **WHEN** se inicia un proceso sin modelo residente con artefactos válidos locales
- **THEN** prepara el modelo antes de declarar disponibilidad y la primera búsqueda posterior reutiliza esa preparación sin una segunda carga

#### Scenario: Solicitudes de preparación simultáneas
- **WHEN** dos consumidores solicitan preparación mientras aún no ha terminado
- **THEN** comparten el mismo intento y no publican estados de éxito ni instancias parcialmente preparadas

#### Scenario: Nueva preparación de una instancia lista
- **WHEN** se solicita preparar una instancia ya disponible
- **THEN** conserva la instancia y la configuración verificadas sin recargar pesos ni descargar artefactos

### Requirement: Fallo de preparación seguro y recuperable
Una preparación fallida SHALL comunicar indisponibilidad sin dejar el modelo
parcialmente listo ni exponer rutas o secretos. El servicio SHALL permitir
recuperarse mediante corrección operativa y reinicio, sin alterar pesos, versiones
ni validaciones. Las búsquedas no SHALL ocultar el fallo con datos de ejemplo.

#### Scenario: Manifiesto ausente o alterado
- **WHEN** falta el manifiesto o falla la verificación de un artefacto
- **THEN** la preparación falla, no se declara disponibilidad ni se omiten checksums, TLS o revisión para continuar

#### Scenario: Consumidores de un intento fallido
- **WHEN** falla un intento de preparación compartido por consumidores simultáneos
- **THEN** todos reciben fallo y ninguna consulta utiliza el estado parcial

#### Scenario: Corrección del entorno y reinicio
- **WHEN** el operador corrige el manifiesto/configuración y reinicia el proceso
- **THEN** una nueva preparación puede completar y las consultas recuperan evidencia real sin reingestar ni borrar datos

### Requirement: Evaluación trazable de recuperación y citas
La evaluación SHALL registrar casos con evidencia, sin respuesta y adversariales,
con identidad, versión, página y pasaje comprobables cuando correspondan. SHALL
separar evidencia real de dobles y corpus sintético de institucional; las preguntas
sin respuesta no SHALL convertirse en una promesa de abstención generativa.

#### Scenario: Comparación de evaluación antes y después del cambio
- **WHEN** se comparan ejecuciones del motor previo y del motor estabilizado
- **THEN** identifica commits, modelo, corpus y hashes de casos; compara sobre IDs compartidos y presenta casos nuevos por separado sin atribuir a calidad una diferencia de denominadores

#### Scenario: Caso recuperable y cita comprobable
- **WHEN** se evalúa una pregunta con pasaje esperado en el corpus registrado
- **THEN** el reporte identifica documento, hash, página, pasaje y denominador del acierto top-5, sin confundir validez de cita con pertinencia

#### Scenario: Pregunta sin respuesta en corpus cargado
- **WHEN** una pregunta no tiene evidencia según la anotación de las páginas revisadas
- **THEN** registra los distractores y sus citas sin exigir lista vacía ni inventar un umbral de puntuación o una respuesta generada

#### Scenario: Corpus vacío o proveedor fallido
- **WHEN** se evalúa un corpus realmente vacío o falla el modelo/DB
- **THEN** distingue el éxito vacío del error, conserva fallos en el reporte y no acredita como recuperación real una ejecución con dobles

#### Scenario: Muestras institucionales todavía no autorizadas
- **WHEN** no se dispone de archivos y autorización verificable para un lote institucional
- **THEN** la evaluación puede continuar con muestras sintéticas identificadas y el reporte mantiene la dependencia institucional pendiente

### Requirement: Procedencia de varios documentos
La preparación de un corpus SHALL registrar el ID, título, hash y fuente de
cada documento y SHALL distinguir muestras sintéticas de institucionales.
Un archivo institucional SHALL contar con autorización verificable antes de su ingesta.

#### Scenario: Dos documentos de prueba
- **WHEN** se ingieren dos PDF válidos de distintos ID en el mismo corpus
- **THEN** la recuperación permite verificar el ID, hash, página y fuente de los fragmentos de cada documento

#### Scenario: Muestra institucional pendiente
- **WHEN** falta la autorización de un PDF institucional
- **THEN** el operador lo deja pendiente y puede ejecutar la aceptación con muestras sintéticas

### Requirement: Aceptación de versiones y aislamiento de corpus
La evaluación SHALL comprobar que el corpus configurado y las versiones
activas determinan qué fragmentos pueden recuperarse. SHALL registrar las
identidades, versiones y páginas esperadas con evidencia reproducible.

#### Scenario: Publicación de otra versión del mismo documento
- **WHEN** se ingieren sucesivamente dos contenidos del mismo ID
- **THEN** la búsqueda devuelve fragmentos de la versión activa y excluye los de la versión anterior

#### Scenario: Documento en un corpus distinto
- **WHEN** un PDF solo se ingiere en un segundo corpus
- **THEN** no aparece entre los fragmentos de la consulta al primer corpus
