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
