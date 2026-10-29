# Proposal

## Why

La primera búsqueda documental puede pagar la carga diferida de E5 y superar los
15 segundos del cliente; además, el formulario permite nuevos envíos pendientes.
S2 propone estabilizar ese recorrido desde el arranque y comprobarlo con evidencia
reproducible antes de ampliar el asistente.

## What Changes

- Preparar explícitamente E5 en segundo plano al iniciar cada proceso API,
  reutilizarlo y controlar inicialización concurrente/fallida sin bloquear SQL.
- Añadir una comprobación documental separada de `/api/v1/salud`; responder 503
  durante preparación/fallo sin trasladar la carga del modelo a una búsqueda.
- Impedir envíos documentales duplicados, conservar la consulta y asociar cada
  resultado/reintento a la solicitud correcta. Reutilizar carga, vacío, error y
  reintento existentes; no reconstruirlos ni ampliar el timeout como solución.
- Diagnosticar el servidor PostgreSQL local de pruebas de forma independiente;
  preparar arranque, reinicio y aceptación fría con DB/modelo/API/Flutter reales.
- Ampliar casos y reportes del evaluador existente, diferenciando preguntas sin
  evidencia, corpus vacío y errores; autorización institucional separada.
- Documentar por responsable el sistema entregado y su ciclo de vida. Proponer
  vista integrada con C4 contexto/contenedores, fuentes editables e imágenes
  sincronizadas; mantener los registros históricos sin modificaciones.

Esta rama contiene **solo planificación**. La semana no tiene fechas ni capacidad
humana confirmadas. Referencia: 4 h de entrega + 1 h coordinación/cierre + 1 h
reserva por persona; se prioriza el mínimo de arranque/UX/aceptación. Revisión
conjunta semanal con apoyo de Codex, sin revisores individuales obligatorios.

## Capabilities

### New Capabilities

Ninguna: el ciclo de preparación pertenece a la recuperación ya existente.

### Modified Capabilities

- `recuperacion-documental`: preparación explícita y reutilización del modelo,
  concurrencia y fallo recuperable; evaluación trazable de evidencia recuperada.
- `cliente-consulta`: interacción documental pendiente sin duplicados, coherencia
  entre consulta/resultados y conservación de entrada al reintentar.
- `desarrollo-reproducible`: disponibilidad documental diferenciada de salud SQL,
  aceptación fría/reinicio/fallos y operación aislada de PostgreSQL de pruebas.

`consulta-plazas` y `consulta-sql-asistente` conservan sus requisitos: se comprueba
su regresión, sin volver a implementar la herramienta integrada por PR #9 y
consolidada/archivada por PR #10.

## Impact

Base verificada: `main`/`origin/main` en `b3413ee1fdb8df4925f7ff9c2fb131b5a5da23c2`,
limpia tras fetch; rama documental `docs/planificacion-sprint-02`. No había cambios
OpenSpec activos. Bootstrap permanece en la etiqueta `archivo/bootstrap-willakuy`.

Áreas previstas: `embeddings/` y `retrieval/` del paquete RAG; composición y
lifespan del backend; formulario documental Flutter; runner de aceptación, Compose
y CI; fixtures/evaluador de Elio y documentación. No se prevén nuevas dependencias,
versiones, lockfiles, tablas ni migraciones. El diseño contiene la extensión aditiva
del contrato HTTP y del ciclo interno; los contratos vigentes se actualizarán con
sus pruebas al implementar, no se publican aquí como ya entregados.

Hechos leídos: `E5Encoder._load` es diferido y protegido por lock al codificar;
el backend retiene un proveedor cargado bajo lock; Flutter usa 15 s y ya tiene
estados/reintento. El timeout de primera consulta y el posterior timeout de
`127.0.0.1:55432` son evidencia histórica local, no nuevas reproducciones de esta
planificación ni prueba de una causa común. La CI histórica aprobada no prueba S2.

Fuera de esta semana: generación LLM, grafo/conversación SQL, OCR, Android,
WhatsApp y despliegue institucional. Permanecen en backlog del MVP1 junto con
documentación extensa, C4 componentes y corpus institucional si no hay autorización.
Detalle de reparto, capacidad y cierre: `docs/00-gestion/sprint-02.md`.
