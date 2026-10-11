# Spec Delta

## Purpose

Permitir que cualquier integrante reproduzca el entorno y compruebe su disponibilidad
sin depender de procesos o configuración privada de otro integrante.

## ADDED Requirements

### Requirement: Arranque desde un clon limpio
El proyecto SHALL proporcionar instrucciones versionadas para iniciar API, base
de datos y cliente web desde un clon limpio, con versiones de herramientas y
configuración de ejemplo sin credenciales reales.

#### Scenario: Reproducción por un compañero
- **WHEN** un integrante distinto del autor sigue la guía desde un clon limpio
- **THEN** inicia los componentes y completa una consulta de plaza y una recuperación documental de referencia

#### Scenario: Falta configuración obligatoria
- **WHEN** se inicia la API sin una configuración indispensable
- **THEN** informa qué configuración falta sin imprimir secretos y no comunica disponibilidad falsa

### Requirement: Salud verificable
La API SHALL exponer una comprobación de salud que informe si puede consultar la
base de datos; SHALL devolver un estado de indisponibilidad cuando no pueda hacerlo.

#### Scenario: Base disponible
- **WHEN** se solicita salud y la consulta de comprobación a la base funciona
- **THEN** responde HTTP 200 e informa disponibilidad

#### Scenario: Base no disponible
- **WHEN** se solicita salud y la base está detenida o rechaza la conexión
- **THEN** responde HTTP 503 sin filtrar la cadena de conexión y no informa estado saludable

### Requirement: Validación automática del código incorporado
Cada PR de implementación SHALL ejecutar las comprobaciones aplicables del código
incorporado y mostrar su resultado; un fallo SHALL impedir considerarlo terminado.

#### Scenario: Prueba funcional falla
- **WHEN** falla una prueba de un comportamiento incorporado en un PR
- **THEN** la ejecución informa fallo y el equipo mantiene la tarea pendiente hasta corregir o resolver su causa
