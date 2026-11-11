## Context

La herramienta [SQL v1](../../../docs/api/asistente-sql-interface.md) recibe
operaciones tipadas y conserva privacidad, vigencia en America/Lima, URL de fuente
y límites de lectura. El listado, detalle y catálogos existentes son la referencia
de regresión. Se implementa a partir de `main` en `6d6c4a2`.

## Goals / Non-Goals

**Objetivo.** Resolver preguntas acotadas de plazas en Flutter con datos de SQL
y una ruta reproducible con PostgreSQL real.

**Alcance diferido.** Preguntas abiertas, chat con memoria, LangGraph, LLM,
mezcla de datos documentales y SQL, WhatsApp y publicación externa del piloto.
El [PR #31](https://github.com/WillimasRusbelths/WILLAKUY/pull/31) conserva
la aceptación generativa del Sprint 3 y su error 504 pendiente.

## Decisions

### Interpretación acotada

El intérprete es una función pura. La gramática versionada cubre consultas
del tipo «¿Qué plazas vigentes hay?», «plazas vigentes en UGEL-DEMO-A»,
«detalle demo-001» y «¿Qué UGEL están disponibles?». Los ejemplos con
identificadores son sintéticos. Se normalizan espacios de entrada y palabras
de control sin transformar el valor literal de UGEL o ID. Una consulta
ambigua, documental, mixta o fuera de la gramática devuelve `no_soportada`
sin invocar la herramienta. Una UGEL desconocida se consulta con el filtro
literal y puede devolver un resultado vacío.

### Contrato y composición

| Situación | Estado HTTP | Resultado |
|---|---:|---|
| Consulta admitida | 200 | `consulta`, `estado:resultado`, `operacion`, `origen:SQL`, `datos` del schema SQL correspondiente |
| Consulta válida fuera de la gramática | 200 | `consulta` y `estado:no_soportada` |
| Entrada inválida | 422 | Error validado, sin acceso SQL |
| Detalle privado o inexistente | 404 | Error indistinguible |
| Herramienta apagada o DB no disponible | 503 | Código estable según la causa |
| Límite de consulta SQL agotado | 504 | Error seguro y posibilidad de reintento |
| Fallo inesperado | 500 | Error genérico sin detalles internos |

El POST recibe únicamente `{"consulta":"..."}`, con texto recortado de 1 a
500 caracteres. Los fallos usan el sobre de error de la API y códigos
documentados en OpenAPI. La capa HTTP invoca una vez la herramienta por
solicitud admitida y utiliza el pool del backend. Se conserva
`ASISTENTE_SQL_HABILITADO=false` por defecto. El perfil de aceptación se
habilita localmente y usa bases temporales. La decisión de acceso y publicación
del piloto queda pendiente de acuerdo institucional.

Juanjo es responsable de OpenAPI y de las inserciones mínimas en el ensamblaje
HTTP. La lógica propia del asistente vive en módulos nuevos. Si el PR #31 llega
primero a main, Juanjo conserva ambos contratos en el rebase y ejecuta las
regresiones antes de integrar. Las rutas documentales y el código de citas de S3
se mantienen fuera de las tareas S4.

### Cliente y evidencia

Flutter agrega una entrada «Asistente de plazas» y reutiliza los modelos de
plazas y el control de enlace de fuente cuando corresponda. La pantalla
distingue resultados, ausencia de coincidencias, pregunta no soportada y
servicio no disponible. Conserva el borrador en fallos recuperables y evita
envíos simultáneos de la misma consulta. Las pruebas con dobles son aisladas.
El cierre exige un recorrido web con datos de PostgreSQL 16 y una revisión
conjunta con evidencias por responsable.

## Risks / Trade-offs

- La gramática inicial limita las preguntas reconocidas. La pantalla muestra
  ejemplos claros y deriva una solicitud fuera de alcance sin aproximar filtros.
- El ensamblaje y OpenAPI son puntos compartidos con S3. Se coordinan con
  Juanjo y se verifican los dos contratos tras cualquier rebase.
- El 504 de Ollama pertenece a la aceptación S3. Si se trabaja en ambas tareas
  durante la misma semana, se ajusta la capacidad antes de asignar nuevas horas.

## Migration Plan

Agregar módulos, contrato y recorrido de prueba en ramas cortas desde main.
Este plan reutiliza el esquema SQL vigente y no requiere migraciones de datos.
Verificar PostgreSQL real, regresiones y contrato antes de integrar código.
