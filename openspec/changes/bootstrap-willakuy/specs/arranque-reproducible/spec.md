# Spec Delta

## Purpose

Establecer un arranque mínimo, observable y reproducible de Flutter web,
FastAPI y PostgreSQL para que el equipo valide la base técnica antes de añadir
comportamiento del dominio de WILLAKUY.

## ADDED Requirements

### Requirement: Configuración validada y segura

La API SHALL obtener su configuración del entorno, validarla antes de servir
tráfico y mantener secretos fuera de archivos versionados, respuestas y logs. El
repositorio SHALL incluir un ejemplo inocuo con todos los nombres requeridos.

#### Scenario: Configuración válida

- **WHEN** un integrante inicia la API con todas las variables requeridas y valores válidos
- **THEN** la API inicia y queda disponible en la dirección documentada

#### Scenario: Configuración requerida ausente o inválida

- **WHEN** un integrante inicia la API con una variable requerida ausente o mal formada
- **THEN** el proceso termina con código de error antes de servir tráfico y muestra un diagnóstico accionable sin revelar secretos

#### Scenario: Ejemplo de configuración versionado

- **WHEN** un integrante inspecciona el archivo de ejemplo y los archivos rastreados por Git
- **THEN** encuentra los nombres y valores locales necesarios, pero no credenciales ni tokens reales

### Requirement: Vida del proceso independiente de PostgreSQL

La API SHALL exponer `GET /health/live` sin autenticación para indicar únicamente
que el proceso HTTP puede responder. Una respuesta saludable SHALL usar HTTP 200
y un cuerpo JSON estable con `status` igual a `ok`.

#### Scenario: Proceso disponible

- **WHEN** un cliente solicita `GET /health/live` mientras la API está ejecutándose
- **THEN** recibe HTTP 200 y un JSON cuyo campo `status` es `ok`

#### Scenario: Base de datos no disponible

- **WHEN** PostgreSQL deja de estar disponible pero el proceso de API continúa ejecutándose
- **THEN** `GET /health/live` sigue respondiendo HTTP 200 con `status` igual a `ok`

#### Scenario: La API inicia con PostgreSQL no disponible

- **WHEN** la API inicia con una configuración válida pero PostgreSQL no está disponible
- **THEN** el proceso HTTP inicia, GET /health/live responde HTTP 200 y GET /health/ready responde HTTP 503 sin revelar información sensible

### Requirement: Disponibilidad dependiente de PostgreSQL

La API SHALL exponer `GET /health/ready` sin autenticación y realizar una
comprobación real y acotada de PostgreSQL. No SHALL incluir una cadena de conexión,
credencial, traza ni detalle interno en la respuesta.

#### Scenario: API y base listas

- **WHEN** un cliente solicita `GET /health/ready` y la API puede ejecutar la comprobación documentada sobre PostgreSQL
- **THEN** recibe HTTP 200 y un JSON cuyo campo `status` es `ready`

#### Scenario: Base de datos no disponible

- **WHEN** un cliente solicita `GET /health/ready` y PostgreSQL está detenido, inaccesible o excede el tiempo límite
- **THEN** recibe HTTP 503 dentro del tiempo límite configurado y un JSON cuyo campo `status` es `not_ready`, sin información sensible

#### Scenario: Recuperación de la base

- **WHEN** PostgreSQL vuelve a estar disponible después de una respuesta no lista
- **THEN** una solicitud posterior a `GET /health/ready` responde HTTP 200 sin reiniciar obligatoriamente la API

### Requirement: PostgreSQL y API reproducibles con Compose

El repositorio SHALL declarar PostgreSQL y la API de desarrollo con Docker
Compose, health checks y almacenamiento local identificable. Los comandos
documentados SHALL permitir crear el entorno desde un clon limpio sin depender de
un servicio institucional.

#### Scenario: Primer arranque local

- **WHEN** un integrante con los prerrequisitos documentados copia la configuración de ejemplo y ejecuta los comandos de arranque
- **THEN** Compose crea PostgreSQL y la API, y ambos alcanzan el estado saludable documentado

#### Scenario: Configuración de Compose inválida

- **WHEN** un integrante valida la definición Compose sin los valores requeridos o con sintaxis inválida
- **THEN** la validación o el arranque falla de forma visible en lugar de usar silenciosamente credenciales de producción

### Requirement: Línea base de migraciones sin dominio

El repositorio SHALL incluir una configuración de Alembic conectada al mismo
PostgreSQL y una revisión base sin tablas del dominio. Aplicar la migración SHALL
ser repetible y dejar la base en la revisión `head`.

#### Scenario: Base vacía

- **WHEN** un integrante ejecuta la actualización de Alembic hasta `head` sobre una base vacía
- **THEN** el comando termina correctamente, registra la revisión actual y no crea tablas de convocatorias, oportunidades, usuarios, auditoría ni IA

#### Scenario: Migración repetida

- **WHEN** un integrante vuelve a ejecutar la actualización hasta `head` sin nuevas revisiones
- **THEN** el comando termina correctamente y no produce cambios adicionales de esquema

### Requirement: Cliente Flutter muestra conexión real

El cliente Flutter web SHALL obtener la URL base de la API desde configuración de
ejecución y consultar realmente el endpoint de disponibilidad. La pantalla mínima
SHALL representar carga, conexión confirmada y error con reintento; no SHALL usar
una respuesta hardcodeada en un build de aplicación.

#### Scenario: Conexión confirmada

- **WHEN** el cliente se abre con una URL válida y `GET /health/ready` responde HTTP 200 con el contrato esperado
- **THEN** la pantalla abandona el estado de carga y muestra que WILLAKUY está conectado

#### Scenario: Error de conexión del cliente

- **WHEN** la URL no es alcanzable, la solicitud vence, el servidor responde un estado no exitoso o el cuerpo no cumple el contrato
- **THEN** la pantalla muestra un estado de error comprensible y una acción de reintento sin fabricar un estado conectado

#### Scenario: Reintento exitoso

- **WHEN** el usuario activa reintento después de un error y la API ya está lista
- **THEN** el cliente ejecuta una nueva solicitud, muestra carga durante la comprobación y luego muestra conexión confirmada

### Requirement: Verificación automatizada básica

El repositorio SHALL ejecutar en integración continua el análisis estático y las
pruebas automatizadas aplicables de API y Flutter, además de verificar una
migración sobre PostgreSQL limpio. Un fallo SHALL producir un job no exitoso.

#### Scenario: Cambio válido

- **WHEN** CI evalúa una revisión que satisface análisis, pruebas y migración limpia
- **THEN** todos los jobs obligatorios terminan exitosamente

#### Scenario: Regresión detectable

- **WHEN** una prueba, análisis estático o migración obligatoria falla
- **THEN** CI termina con estado no exitoso e identifica el comando que falló

### Requirement: Guía de arranque verificable

La documentación SHALL enumerar prerrequisitos y versiones, configuración,
arranque, migración, ejecución del cliente, health checks, pruebas, parada y
solución de los tres fallos previstos: configuración inválida, PostgreSQL no
disponible y cliente sin conexión.

#### Scenario: Reproducción por otro integrante

- **WHEN** un integrante distinto sigue la guía desde un clon limpio y dispone de los prerrequisitos declarados
- **THEN** puede alcanzar el health listo, abrir el cliente conectado y ejecutar las comprobaciones sin conocimiento oral adicional

#### Scenario: Prerrequisito ausente

- **WHEN** falta Docker, Python, Flutter u otro prerrequisito declarado
- **THEN** la guía permite identificar la dependencia faltante sin afirmar que el arranque fue validado
