# S3 · H1 — propuesta de adaptación a BeatAPI

**Propuesta de Henry. El equipo no la ha aprobado ni la han revisado Juanjo ni
Jhonathan.** No sustituye el perfil Ollama de
[D1](../../openspec/changes/sprint-03-respuestas-documentales-citadas/design.md) mientras
no se acuerde. Los resultados manuales son evidencia preliminar, no aceptación del sprint.
No se han editado `tasks.md`, el diseño, las specs ni `sprint-03.md`; Elio coordina el checklist.

## 1. Por qué y qué cambia

Henry no puede ejecutar un modelo generativo local por limitaciones de hardware. D1 y la
tarea 2.1 excluyen explícitamente nube y servicios de pago y dicen que un proveedor remoto
«requiere una decisión posterior»: esto es esa propuesta, no esa decisión. Se conservan el
recuperador E5, el evaluador de recuperación, las citas resueltas por el servidor, la
validación estricta, la abstención diferenciada de los fallos, una llamada como máximo y
ningún reintento automático.

| Aspecto | Diseño vigente (D1) | Propuesta |
|---|---|---|
| Proveedor | Ollama local, loopback o red privada | BeatAPI, servicio externo por HTTPS |
| Modelo candidato | `qwen2.5:1.5b-instruct-q4_K_M` | `glm-5.3-flash-free` |
| Endpoint | `POST /api/chat` nativo | `POST https://api.beatapi.io/v1/chat/completions` |
| Identidad del modelo | tag + digest completo + licencia | alias remoto sin versión ni digest publicados (§3) |
| Preparación | descarga y verificación de pesos | no hay pesos que preparar; solo credenciales y conectividad |
| Datos | no salen del equipo | pregunta y fragmentos salen hacia un tercero (§7) |

## 2. Comprobado y pendiente

Las dos pruebas siguientes las hizo Henry a mano con casos **sintéticos**; no hay artefactos
en el repositorio y no se han reproducido en esta entrega. Se conservan como evidencia preliminar.

| Hecho | Estado |
|---|---|
| Pregunta con respuesta: respuesta correcta con cita F1 y JSON válido, 7,46 s | Observado manualmente |
| Pregunta sin respuesta: abstención correcta con afirmaciones vacías, 11,6 s | Observado manualmente |
| Un 429 del proveedor y un intento sin respuesta HTTP | Observados manualmente; causa sin determinar |
| Endpoint usado | `https://api.beatapi.io/v1/chat/completions` (informado por Henry) |
| Muestra | Dos casos: no sirve para estimar latencia, fidelidad ni tasa de fallos |

**Pendiente de verificar** (nada de esto se afirma): documentación oficial del proveedor;
soporte real de `response_format`/esquema JSON, `seed` y `temperature: 0`; valores y
presencia de `finish_reason`; si el modelo gasta `max_tokens` en razonamiento y trunca la
salida; límites de tasa y cuota del plan gratuito; política de retención y de uso de los
datos enviados; términos y licencia; latencia con más muestras; estabilidad del alias en el
tiempo; fidelidad en español sobre el corpus de referencia.

## 3. Identidad del modelo y reproducibilidad

BeatAPI no publica (que se sepa) versión ni digest de `glm-5.3-flash-free`, y esta
propuesta **no inventa ninguno**. El borrador [`perfil.json`](../../tecnologia/rag/src/willakuy_rag/llm/perfil.json)
deja esos campos en `null` con el motivo. Cada ejecución debe registrar: el alias solicitado,
los campos que devuelva el proveedor (`model`, `id`, `created`, `system_fingerprint` si
existen; el transporte ya los captura), fecha y hora, parámetros, y hash del prompt y del
dataset. El alias puede cambiar sin aviso, así que las ejecuciones no se comparan como si
usaran el mismo artefacto y no son reproducibles bit a bit. Esto afecta a la spec
«Perfil de inferencia local verificable» (integridad de artefactos), que no se cumple tal cual.

## 4. Configuración por variables de entorno

Solo nombres; nunca valores. El paquete RAG **no lee el entorno**: el backend lo lee y construye
el cliente con parámetros explícitos (D4: configuración exclusivamente backend).

| Variable | Uso |
|---|---|
| `WILLAKUY_LLM_ENABLED` | `false` si falta; sin ella la generación queda indisponible y SQL/GET siguen operativos |
| `WILLAKUY_LLM_BASE_URL` | Base de la API, p. ej. la del proveedor hasta `/v1`; el cliente añade `/chat/completions` |
| `WILLAKUY_LLM_MODEL` | Modelo solicitado |
| `WILLAKUY_LLM_API_KEY` | **Nombre propuesto, a acordar con Juanjo.** El operador la alimenta desde su variable de sesión `BEATAPI_API_KEY` |

Reglas implementadas en el transporte: HTTPS obligatorio (HTTP solo en loopback), sin
credenciales, consulta ni fragmento en la URL, TLS verificado, sin redirecciones, clave
ausente de `repr`, excepciones y mensajes. Reglas a cumplir por quien integre: la clave no
va a archivos, logs, OpenAPI, ejemplos, artefactos ni CI en claro (en GitHub, solo como secreto).

## 5. Límites

| Límite | Valor | Notas |
|---|---|---|
| Plazo total de la llamada | 20 s | `asyncio.timeout` envuelve conexión, envío y **lectura completa** del cuerpo; no es solo un timeout de lectura. Un servidor que gotea bytes no lo evade (hay prueba) |
| Conexión | 2 s | Además del plazo total |
| Respuesta | 64 KiB | Se corta durante la lectura, no después |
| Contexto enviado | 6000 B UTF-8 | Fragmentos completos; se retiran del final; si ninguno cabe, fallo, no abstención |
| Salida | `max_tokens` 256 | A validar por el riesgo descrito en §2 |
| Llamadas por solicitud | 1, sin reintentos | Un reintento es una solicitud nueva del usuario |
| Operación completa / POST Flutter | 25 s / 30 s | Del backend (J2) y de Flutter; sin cambios |

Las latencias de §2 caben en 20 s, pero con dos muestras no demuestran que el límite se
cumpla de forma sostenida.

## 6. Manejo de errores

El transporte clasifica cada fallo con un motivo interno (`MotivoGeneracion`) que sirve para
registros y evaluación y no se expone. El mensaje que ve el cliente es fijo. Los códigos HTTP
de D2 no cambian.

| Situación | Motivo interno | HTTP propuesto |
|---|---|---|
| 429 del proveedor (tasa o cuota) | `proveedor_limitado` | 503 `GENERACION_NO_DISPONIBLE` |
| 401, 403, 404 (clave o modelo rechazados) | `no_configurado` | 503 |
| Sin respuesta HTTP: red, DNS, TLS | `conexion` | 503 |
| Plazo total, timeout de httpx o 408 | `agotado` | 504 `GENERACION_AGOTADA` |
| 5xx u otros estados, cuerpo >64 KiB, JSON ilegible, `finish_reason` distinto de `stop` | `respuesta_invalida` | 503 |
| Esquema o citas inválidos | `propuesta_invalida` | 503 |
| Ningún fragmento cabe en 6000 B | `contexto_excedido` | 503 |
| `sin_evidencia: true` con lista vacía, o recuperación vacía | — | 200 `sin_evidencia` |

**Límite del proveedor frente a cupo local.** El 429 del contrato D2 (`GENERACION_OCUPADA`)
significa que *este proceso* ya tiene una generación activa y lo decide el backend sin llamar
al proveedor. Un 429 que devuelve BeatAPI es un fallo del proveedor: el generador no tiene un
motivo de «ocupado» y lo reporta como `proveedor_limitado`. La propuesta lo mapea a 503; hay
que **confirmarlo con Juanjo** (alternativa: un código propio). Ningún fallo se convierte en
abstención exitosa, y todos conservan las fuentes recuperadas de forma confiable.

## 7. Privacidad

La pregunta y hasta cinco fragmentos (6000 B como máximo) **salen del equipo** hacia un tercero.
Por tanto:

- Solo corpus y consultas **sintéticos identificados**. No se envían PDFs reales, documentos
  institucionales sin autorización ni datos personales (AGENTS.md). Esta propuesta no autoriza
  corpus institucional.
- Antes de cualquier uso distinto hay que revisar la política de retención y entrenamiento del
  proveedor (pendiente, §2) y contar con autorización verificable.
- No se registran prompts, fragmentos ni respuestas completas en logs del servicio.
- El texto de los PDFs sigue siendo dato: viaja como JSON escapado dentro de un único mensaje
  de usuario, nunca como rol de sistema ni herramienta.
- EL2 e I3 deben usar exclusivamente fixtures sintéticos.

## 8. Qué hay implementado de H2 (aislado, con dobles)

Detalle y comandos en [`tecnologia/rag/README.md`](../../tecnologia/rag/README.md).
Está construido contra interfaces inyectables y probado con dobles **solo en tests**; esas
pruebas no acreditan calidad semántica, compatibilidad con BeatAPI ni aceptación del sprint.

| Pieza | Ruta |
|---|---|
| Validación estricta de la propuesta | `willakuy_rag/respuestas/modelos.py` |
| Preparación de evidencias, IDs `F1…F5` y mapa de fuentes del servidor | `willakuy_rag/respuestas/evidencias.py` |
| Presupuesto de contexto y mensajes | `willakuy_rag/prompts/contexto.py` |
| Servicio con retriever y generador inyectables | `willakuy_rag/respuestas/servicio.py` |
| Fallos con motivo interno | `willakuy_rag/respuestas/errores.py` |
| Transporte chat-completions (**no integrable todavía**) | `willakuy_rag/llm/cliente.py` |

Desviación respecto al texto de D1 a coordinar con Juanjo: el generador recibe los **mensajes ya
acotados** (`generar(mensajes) -> SalidaGenerador`) y no `(consulta, evidencias)`. El servicio
debe construir el contexto porque necesita saber qué fragmentos se retiraron para rechazar citas
a evidencia que el modelo no vio.

### Garantías revisadas (y su alcance)

- **Fuentes.** En una respuesta `respondida`, las fuentes son exactamente las citadas, y las
  citas solo pueden referirse a fragmentos que **sí se enviaron** al modelo (los retirados por
  presupuesto se rechazan). En un `GeneracionError` (503/504) las fuentes son toda la evidencia
  confiable recuperada, incluida la que el presupuesto dejó fuera: sirven para el modo degradado
  de D3 y **no** significan que se enviaran al modelo.
- **Event loop.** `Retriever.buscar()` ya ejecuta E5 y PostgreSQL con `asyncio.to_thread`; el
  servicio solo suma trabajo de CPU despreciable (≤5 fragmentos). Hay una prueba con un
  `Retriever` real, almacén sustituido y una consulta bloqueante de 0,4 s en la que el bucle
  siguió latiendo, con la consulta en otro hilo. No se probó con PostgreSQL ni E5 reales.
- **Cancelación y cierre.** `CancelledError` y los plazos externos (los 25 s del backend) se
  propagan sin convertirse en `GeneracionError`; el cliente HTTP y el cuerpo de la respuesta se
  cierran en éxito, error de estado, exceso de tamaño, plazo agotado y cancelación (probado
  con transportes que cuentan los cierres).
- **Costo de TLS.** Construir un `httpx.AsyncClient` carga el almacén de certificados
  (~0,8–1,1 s medidos en esta máquina Windows). Hecho en cada llamada, bloqueaba el event loop
  dentro de los 20 s y el plazo no podía interrumpirlo. El contexto TLS verificado ahora se crea
  una vez al construir el cliente (en el arranque del backend) y se reutiliza.
- **Secretos.** Ningún error incluye clave, URL, cabeceras ni cuerpo del proveedor; cualquier
  excepción no prevista del cliente se normaliza a `respuesta_invalida`.
- **Rechazos añadidos en la revisión:** claves no ASCII o con espacios, `base_url` con saltos de
  línea o no ASCII, texto con sustitutos Unicode sueltos (que no se pueden serializar en UTF-8)
  y JSON anidado hasta el tope de 64 KiB.

### Bloqueos para declarar H2 listo para integrar

1. **`httpx` no es dependencia runtime del paquete RAG.** Solo está fijado como herramienta de
   desarrollo en la raíz. Declararlo en `tecnologia/rag/pyproject.toml` y reconciliar `uv.lock`
   corresponde a Juanjo; esta entrega no toca ninguno. Hasta entonces, un entorno sin dev
   falla con `RagUnavailableError`.
2. Contrato con Juanjo sin cerrar: mapeo del 429 del proveedor, nombre de la variable de clave,
   y la firma `generar(mensajes)`.
3. Verificación real de BeatAPI (H3), que requiere clave y red; **no se hizo ninguna llamada real**.
4. Aprobación del equipo de este cambio de proveedor.

## 9. Coordinación necesaria

| Con | Qué cambia | Acción |
|---|---|---|
| **Juanjo** J1 | Códigos D2 sin cambio; falta confirmar 429 del proveedor ⇒ 503 y que el mensaje fijo no nombre al proveedor | Revisar este documento antes de congelar el contrato; añadir ejemplos 503/504 con fuentes |
| Juanjo J2 | Backend lee `ENABLED/BASE_URL/MODEL/API_KEY`, valida HTTPS, construye `ClienteChatCompletions` y lo inyecta; mantiene el cupo único y el plazo de 25 s | La clave nunca en logs, esquemas ni `openapi.yaml`; arranque intacto con generación deshabilitada |
| Juanjo J3 | Declarar `httpx` runtime y reconciliar `uv.lock` sin actualizar versiones; C4 con proveedor externo en lugar de servidor local | Imagen y editable juntos |
| **Jhonathan** I1 | No hay servidor ni pesos que preparar, ni RAM/digest que medir | Pasa a ser un chequeo de conectividad y de presencia de clave sin imprimirla; `.env.example` y Compose solo con nombres vacíos |
| Jhonathan I2 | La ejecución generativa necesita un secreto | Secreto de GitHub o entorno local; fallar si falta; no exponerlo en artefactos; CI anterior intacta |
| Jhonathan I3 | «Interrumpir el proveedor y que vuelva» no es posible con un tercero | Simular el fallo solo en el runner con una URL o clave inválida y restaurarla; registrar 429 como resultado, no reintentar |
| Aviso Elio (EL2) | Perfil sin digest; el 429 aconseja ejecución secuencial; solo fixtures sintéticos | Registrar `model` devuelto y fecha |
| Aviso Williams | Sin cambio de contrato; el texto de error no debe nombrar al proveedor | — |

### Ediciones propuestas a los artefactos compartidos (no aplicadas)

Se harían con `/opsx:update` solo después del acuerdo del equipo; Elio actualiza `tasks.md`.

- `design.md` D1/D4/Riesgos: perfil remoto, ausencia de digest, nuevas variables, privacidad.
- `proposal.md` y `sprint-03.md`: retirar «sin nube/sin cuenta externa» y el perfil Ollama.
- Spec `desarrollo-reproducible`: el requisito «Perfil de inferencia local verificable» y el
  escenario del proveedor interrumpido.
- `tasks.md` 2.1, 4.1, 4.2 y 4.3: criterios de aceptación de identidad, preparación y fallo.

## 10. Riesgos

Plan gratuito sin SLA ni cuota publicada; 429 intermitentes; dependencia de red y de un
tercero; deriva silenciosa del alias; posible consumo de `max_tokens` por razonamiento; salida
de datos; secreto en CI; resultados sobre un corpus sintético pequeño que no representan un
acervo institucional.

## 11. Referencias

[Sprint 3](sprint-03.md) ·
[Diseño](../../openspec/changes/sprint-03-respuestas-documentales-citadas/design.md) ·
[Tareas](../../openspec/changes/sprint-03-respuestas-documentales-citadas/tasks.md) ·
[Contrato RAG](../api/rag-interface.md) ·
[Perfil borrador](../../tecnologia/rag/src/willakuy_rag/llm/perfil.json)
