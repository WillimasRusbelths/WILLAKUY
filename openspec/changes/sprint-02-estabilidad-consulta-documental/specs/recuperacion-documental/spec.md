# Spec Delta

## ADDED Requirements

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
