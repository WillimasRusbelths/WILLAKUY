# Design

## Context

Ver motivación en [proposal.md](proposal.md). Base inspeccionada: main `2a9dfc1`.

| Hallazgo actual | Consecuencia para S3 |
|---|---|
| RAG ya ofrece preparar/comprobar/buscar; API conserva un proveedor por lifespan | Reutilizar ese proveedor y sus fragmentos; no reentrenar ni cargar otro E5 |
| OpenAPI y tests verifican exactamente seis rutas GET | Publicar el séptimo contrato runtime junto con backend/tests, no en este PR documental |
| Flutter tiene guarda y reintento de búsqueda; repositorio solo GET con 15 s | Añadir POST y estado de operación, conservando 15 s para los GET |
| CORS permite GET | Juan añadirá POST al origen permitido con pruebas de preflight |
| `rag/llm` y `rag/prompts` solo contienen marcadores; no hay generador | Crear un adaptador pequeño y un servicio de respuesta dentro del paquete RAG |
| Evaluador actual mide recuperación de 19 casos y citas, no respaldo generado | Reutilizar corpus/IDs, crear evaluación de respuestas separada y conservar los históricos |
| `httpx==0.28.1` está fijado en dev, no como dependencia runtime de RAG | Juan coordina su declaración runtime y lock; no instalar SDK OpenAI/Ollama ni LangGraph para una llamada |

Todo lo que sigue es diseño propuesto; no describe funciones nuevas entregadas.

## Goals / Non-Goals

**Goals:** un recorrido vertical pregunta → evidencia → afirmaciones/citas, abstención
explícita y degradación con fuentes cuando el LLM falla, reproducible en CPU local.

**Non-Goals:** memoria de chat, herramientas ejecutables, agentes/grafo, navegación web,
SQL conversacional, entrenamiento, nuevas tablas o cambios del modelo E5.

## Decisions

### D1. Servicio acotado y adaptador local

Henry implementará un servicio asíncrono de respuesta en `willakuy_rag/respuestas/`,
con un generador inyectable cuyo contrato conceptual es
`generar(consulta, evidencias) -> propuesta`. Juan obtiene el retriever existente
por el ciclo documental; nunca accede desde backend a sus internos ni crea un
retriever por solicitud. Preparar E5 sigue siendo responsabilidad del lifespan S2.

Perfil inicial elegido: servidor **Ollama local**, API nativa `POST /api/chat`,
`stream:false` y `format` con JSON Schema. Modelo candidato:
`qwen2.5:1.5b-instruct-q4_K_M`. H1 fija versión del servidor, digest completo del
modelo/artefactos, licencia, plantilla y parámetros; I1 verifica su ejecución.
El tag observado y su identificador corto `65ec06548149` no sustituyen esa fijación.
No se usa `latest`, nube ni cambio automático a un modelo distinto.

Parámetros iniciales de referencia: temperatura 0, seed 42, contexto 8192 tokens
y salida máxima 256 tokens; H1/I1 registran soporte efectivo de esas opciones.
No garantizan respuestas idénticas entre equipos. Preparación y descarga son pasos
operativos separados y medidos; no ocurren dentro del POST de WILLAKUY.

Se usa HTTP asíncrono con `httpx` ya fijado en el workspace, declarado en runtime
cuando se implemente. URL y modelo vienen solo del operador; el usuario no envía
URLs, prompts de sistema, selección de modelo ni herramientas. Endpoint inicial
en loopback o red privada de Compose, sin redirecciones; TLS permanece verificado
si se configura HTTPS. Un servicio de pago/remoto requiere una decisión posterior.

Alternativa descartada para esta semana: cargar pesos de generación en el proceso
FastAPI o introducir un grafo para una sola llamada, por acoplamiento y alcance.

Fuentes técnicas consultadas el 2026-10-28:
[API chat](https://docs.ollama.com/api/chat),
[salida estructurada](https://docs.ollama.com/capabilities/structured-outputs) y
[modelo candidato](https://ollama.com/library/qwen2.5:1.5b-instruct-q4_K_M).
La ficha publica 986 MB y licencia Apache 2.0; ese tamaño de descarga no demuestra
RAM necesaria, calidad en español ni cumplimiento de los tiempos de este diseño.
La selección es una hipótesis técnica que I1/H3/EL2 deben comprobar, no un benchmark.

### D2. Contrato de salida y entrada HTTP propuestos

Nueva ruta: `POST /api/v1/documentos/responder`, JSON `{"consulta":"..."}`.
Consulta normalizada con trim, 1–500 puntos Unicode, sin campos extra ni parámetros
en URL. Juan coordina/publica entrada, ejemplos y CORS junto con J2/J3. Se conservan
las seis rutas actuales, sus schemas y errores. No se modifica OpenAPI ahora.

Respuesta 200:

```json
{
  "consulta": "Qué formulario se requiere para postular?",
  "estado": "respondida",
  "afirmaciones": [{"texto": "Se requiere el formulario DEMO-A y una copia del diploma.", "citas": ["F1"]}],
  "fuentes": [{"cita_id":"F1", "documento_id":"doc-demo-001", "titulo":"Convocatoria sintética de prueba", "version":"504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110", "pagina":2, "texto":"Para postular se requiere el formulario DEMO-A y una copia del diploma.", "fuente_url":"https://example.org/fixtures/convocatoria-sintetica.pdf"}]
}
```

El ejemplo ilustra forma con datos sintéticos; no es una respuesta runtime ni un
pasaje completo garantizado. La implementación copia el texto real del fragmento.
`respondida`: 1–3 afirmaciones de 1–400 caracteres, cada una con 1–5 referencias
únicas; fuentes únicas y exactamente las citadas. `sin_evidencia`: afirmaciones y
fuentes vacías. En ambos estados se conserva la consulta normalizada exacta.

| HTTP | Schema / significado |
|---|---|
| 200 `respondida` | Afirmaciones y fuentes verificadas estructuralmente; respaldo sujeto a evaluación semántica |
| 200 `sin_evidencia` | Recuperación vacía o abstención explícita del generador, sin afirmaciones |
| 422 | `Error` existente; entrada inválida antes de consultar RAG/LLM |
| 429 | `ErrorGeneracion`: `GENERACION_OCUPADA`, fuentes vacías; no encola trabajo |
| 503 | `ErrorGeneracion`: `GENERACION_NO_DISPONIBLE`, fuentes confiables disponibles o lista vacía si RAG falló |
| 504 | `ErrorGeneracion`: `GENERACION_AGOTADA`, fuentes confiables que ya se obtuvieron |

`ErrorGeneracion` es aditivo solo para este POST: `codigo`, `mensaje` fijo,
`id_solicitud` y `fuentes` con el mismo formato. No modifica `Error` de las rutas
anteriores ni expone errores crudos del modelo, rutas privadas o configuración.
Un 503/504 con fuentes es modo degradado, nunca abstención exitosa.

### D3. Evidencia y validación de propuesta

1. Validar entrada y tomar cupo de generación; obtener el proveedor S2 preparado.
2. Recuperar hasta cinco fragmentos. Verificar/deduplicar por identidad, versión,
   página y hash del texto y asignar IDs F1…F5 locales a esta solicitud.
3. Armar mensajes con fragmentos completos en orden de recuperación y delimitados
   como datos no ejecutables. Presupuesto inicial: 6000 bytes UTF-8 para el conjunto
   de mensajes, incluida pregunta e instrucciones. Retirar fragmentos completos del
   final hasta caber; no cortar pasajes ni cambiar metadatos. Si ninguno cabe por
   tamaño, devolver 503; no convertir un fallo de presupuesto en ausencia de evidencia.
4. Si la recuperación fue vacía, responder `sin_evidencia` sin llamar al LLM. Si
   hay evidencia pero falta configuración LLM, devolver 503 con fuentes confiables.
5. Hacer una única llamada al proveedor. El prompt exige solo hechos del contexto,
   abstención si no alcanza, y una propuesta JSON sin URLs/metadatos nuevos:
   `{"sin_evidencia":false,"afirmaciones":[{"texto":"...","citas":["F1"]}]}`.
   Ollama selecciona oraciones numeradas con un máximo de 64 tokens de salida.
   El adaptador traduce esos números a la propuesta de afirmaciones literales y citas.
6. Validar esquema estricto, límites, coherencia entre estado/listas y referencias.
   `sin_evidencia:true` exige lista vacía. Rechazar toda la propuesta si es inválida,
   llega truncada o tiene referencias desconocidas; no reparar inventando texto ni
   hacer reintentos automáticos. Resolver fuentes desde el mapa del servidor.

Respuesta HTTP del proveedor limitada a 64 KiB; `done:true` y terminación normal
compatibles con el perfil fijado. Las instrucciones del PDF nunca se convierten
en roles de sistema, herramientas ni código. El modelo no accede a SQL o archivos.

No se inventa un umbral de similitud: el corpus S2 devuelve distractores para las
preguntas sin respuesta. La abstención con contexto no vacío es trabajo del LLM
que EL2 debe evaluar. Validación de IDs/JSON no prueba respaldo de una afirmación.
El objetivo de aceptación es cero afirmaciones no respaldadas en los casos
anotados, no una garantía universal sobre documentos no evaluados.

### D4. Límites y aislamiento

Un cupo por proceso para el nuevo POST, sin cola; un worker en el perfil aceptado.
LLM: plazo total 20 s, conexión hasta 2 s; operación completa hasta 25 s y POST
Flutter hasta 30 s. Los GET mantienen 15 s. Son guardas de ejecución propuestas,
no tiempos medidos ni SLO de producción. Se prueban los límites con reloj/HTTP
controlados y se comprueba que el perfil real cabe antes de aceptar el sprint.

El trabajo pesado de recuperación conserva sus hilos existentes; transporte LLM
asíncrono, cupo liberado en todos los caminos y cierre observado de cliente/tareas.
Cancelar HTTP no promete cancelar trabajo interno del servidor LLM. No hay retry
oculto, streaming, sesión ni caché de respuestas. Falla del LLM no cambia la
comprobación de disponibilidad documental S2, que solo acredita E5/almacenamiento.
SQL y GET de evidencia siguen operativos. Reintentar genera una solicitud nueva.

Configuración propuesta exclusivamente backend: `WILLAKUY_LLM_ENABLED` (false
sin configuración), `WILLAKUY_LLM_BASE_URL`, `WILLAKUY_LLM_MODEL` y perfil verificado.
Valores exactos de despliegue/digests los registra H1; I1 no publica claves ni pesos.
No se requieren migraciones ni nuevas tablas. Juan coordina cualquier cambio de
manifiesto/lock; no se actualizan versiones para resolver problemas del entorno.

### D5. Flutter

Extender el repositorio con `responder(consulta)` y modelos tipados separados de
Fragmento; validar estado, consulta, límites, IDs y URLs antes de representar datos.
La pantalla mantiene Buscar evidencia y añade Responder. Ambos comparten la guarda
S2, snapshot de consulta/operación y descarte de respuestas tardías. El teclado
invoca la operación seleccionada; Reintentar conserva esa operación, aunque se
haya editado un borrador. Campos y ambas acciones bloqueados durante la espera.

Renderizar afirmaciones como texto y referencias como controles seguros; permitir
ver pasaje, página y URL HTTP(S) validada. No renderizar HTML/Markdown activo del
modelo. La abstención borra respuestas anteriores. Un error con fuentes muestra
«No se pudo generar la respuesta» y permite revisar evidencia/reintentar, sin
mostrar nombres de proveedores, configuraciones o mensajes internos al usuario.
Plazas, citas de recuperación y comportamiento ante timeout/desmontaje se conservan.

### D6. Evaluación y aceptación

Elio conserva el dataset de recuperación de 19 casos y sus reportes. Crea una suite
separada de respuestas, enlazando IDs de origen, hechos/pasajes esperados y abstención.
Debe cubrir positivos, negativos con distractores, corpus vacío y texto adversarial;
no se impone una cantidad artificial de preguntas ni un umbral sin línea base.

Evaluador: validación estructural automática y revisión semántica registrada por
caso/afirmación con revisor identificado, criterio y pasaje. Si apoya Codex, indicar
esa procedencia; no atribuir revisión humana. Reportar denominadores de respaldo,
citas, abstención correcta y abstención indebida, salida completa y latencias.
Una cita válida o repetir un golden hardcodeado no acredita generación real.
Conservar ejecuciones fallidas y cambios de perfil/prompt; no seleccionar solo
respuestas favorables para el reporte final.

Aceptación de referencia: cada caso anotado esperado debe aprobar estructura y
revisión de respaldo/abstención; cero incidencias abiertas en esa suite acotada.
Casos positivos solo absteniéndose fallan. El modelo, servidor, parámetros, prompt,
dataset, corpus, E5, código, versiones y estado del árbol quedan registrados.

Jhonathan conserva la CI completa actual y añade ejecución separada, explícita y
reproducible para generación local real (workflow manual o runner local con artefactos
verificables). Las pruebas con proveedor controlado comprueban fallo/timeout/formato
pero se rotulan como dobles. El cierre exige una ejecución generativa real con DB,
E5, API y Flutter, más regresión S2; la CI antigua verde no sustituye ese resultado.
Se permite preparación técnica explícita del LLM, medida aparte; no se precalienta
el E5 de la API mediante búsquedas antes del recorrido frío heredado de S2.

### D7. Propiedad y orden

Contratos/schemas/dependencias: Juan. Servicio/prompts/perfil LLM: Henry.
Flutter: Williams. Casos/evaluador/checklist compartido: Elio. Compose, configuración
operativa y runner/workflow: Jhonathan. Cada autor prueba y documenta su entrega.
El plan y sus ejemplos habilitan construcción aislada; la integración real requiere
los proveedores. El diagrama de dependencias y ramas está en el documento de sprint.

## Risks / Trade-offs

- Modelo candidato lento o poco fiel → H1 fija perfil e I1/H3/EL2 lo comprueban;
  no prometer resultados ni aumentar límites silenciosamente. Registrar bloqueo y
  ajustar dentro de reserva; un cambio de alcance/capacidad requiere acuerdo explícito.
- Citas bien formadas con contenido inventado → revisión semántica por afirmación;
  fixture pequeña no acredita calidad de un acervo institucional.
- E5 + LLM compiten por RAM/CPU → perfil CPU de un worker y cupo único; registrar
  recursos reales y límites sin asumir que tamaño de descarga equivale a RAM.
- Runtime incompleto en una rama documental → OpenAPI, CORS y schemas se publican
  con J2/J3, y los manifests con el adaptador correspondiente; mantener CI anterior.
- Conflictos entre autores → responsables exclusivos y ramas cortas desde main;
  Elio actualiza tasks contrastando PRs, con horas de coordinación para todos.

## Migration Plan

Integrar primero esta planificación. Después fijar J1/H1 y construir componentes
aislados en paralelo. Integrar motor/configuración, backend compatible y Flutter;
ejecutar EL2 e I3 y actualizar documentación/diagramas junto con lo entregado.
No se activa automáticamente generación por fusionar el plan.

Rollback funcional: deshabilitar generación y revertir los PR S3 por flujo acordado,
conservando SQL, GET documental y datos. No dejar un contrato runtime anunciado sin
implementación. Archivar S3 solo tras integrar, comprobar casos reales y registrar cierre.

## Open Questions

Fechas de inicio/fin y disponibilidad individual se registran cuando el equipo
las confirme. Corpus institucional y despliegue público siguen en backlog;
no condicionan la construcción y aceptación sintética local de este sprint.
