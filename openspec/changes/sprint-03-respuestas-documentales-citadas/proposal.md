# Proposal

## Why

S2 dejó estable la recuperación con citas, pero WILLAKUY todavía muestra fragmentos
sin redactar una respuesta. El siguiente incremento debe convertir esa evidencia
en una respuesta breve y verificable, y distinguir abstención de fallo técnico.

## What Changes

- Añadir respuesta documental de una sola pregunta, sin historial conversacional:
  recuperar evidencia existente, generar afirmaciones y vincular sus citas a
  documentos/páginas que el servidor ya conoce.
- Diferenciar respuesta, falta de evidencia y generación indisponible; ante fallo
  del LLM permitir revisar las fuentes recuperadas, sin inventar una respuesta.
- Proponer una séptima ruta, `POST /api/v1/documentos/responder`, aditiva a las
  seis actuales; contrato y ejemplos primero, publicación runtime con su implementación.
- Añadir en Flutter un modo Responder separado de Buscar evidencia, con una guarda
  compartida, citas verificables y reintento de la consulta y operación originales.
- Usar inferencia local como perfil inicial, con modelo y servidor fijados/verificados
  durante H1/I1, límites explícitos y generación deshabilitada sin configuración.
- Evaluar respaldo de afirmaciones y abstención con casos anotados; conservar
  separada la evaluación de recuperación y todas las regresiones de S1/S2/SQL.

El usuario autorizó crear e integrar esta planificación en main. Esta entrega no
implementa S3 ni marca sus tareas. No fija fechas ni horas humanas trabajadas.

## Capabilities

### New Capabilities

- `respuesta-documental`: respuesta acotada a evidencia, citas controladas por el
  servidor, abstención y fallos de generación explícitos.

### Modified Capabilities

- `cliente-consulta`: modo de respuesta con afirmaciones/citas y guardas entre
  ambas operaciones, conservando el recorrido de recuperación existente.
- `desarrollo-reproducible`: perfil local de inferencia, aceptación/evaluación
  generativa y regresión independiente del proveedor LLM.

`recuperacion-documental` conserva E5, ingesta, GET de fragmentos y sus garantías:
la restricción «sin generación en S1» sigue aplicando a ese recorrido; el nuevo
POST pertenece a la capacidad distinta de respuesta. SQL/plazas no cambian.

## Impact

Base: main `2a9dfc150c985563fa5aa6224d3d826bbd64e234`, S2 cerrado, cero cambios
OpenSpec activos antes de crear S3. CI de esa base aprobada: 285 Python + 55
subcasos, 32 Flutter y aceptación real. Evidencia en `docs/00-gestion/cierre-s2.md`.

Implementación futura: nuevo servicio/adaptador en `tecnologia/rag/`; composición,
schemas, CORS y ruta en backend; dominio/repositorio/pantalla Flutter; evaluador de
respuestas y aceptación separada; configuración/perfil LLM y documentación.
`httpx==0.28.1` ya está fijado como herramienta dev, pero no es dependencia runtime
del paquete RAG: Juan coordinará declararlo y reconciliar `uv.lock` si el adaptador
lo necesita. No se actualizan versiones ni lockfiles en esta planificación.

Perfil candidato local: Ollama y `qwen2.5:1.5b-instruct-q4_K_M`; H1/I1 deben fijar
identidades completas y probar recursos/contrato, sin usar `latest` ni asumir
calidad o latencia. No se contratan APIs, no se despliegan servicios ni se descargan
pesos aquí. Un fallo de viabilidad mantiene la integración real pendiente.

Fuera de S3: entrenamiento, chat con memoria, grafo/agentes, conexión conversacional
SQL, OCR, corpus institucional sin autorización, Android/WhatsApp y despliegue
público. Permanecen en backlog. Reparto, capacidad, contratos y dependencias:
`docs/00-gestion/sprint-03.md` y `design.md`.
