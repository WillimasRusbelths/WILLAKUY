# Cambio de proveedor LLM del piloto: de GroqCloud a GPT (OpenAI)

Responsable: Henry (motor RAG). Fecha: 2026-12-03, America/Lima.
Rama: `feat/henry-llm-gpt`, creada desde `codex/juanjo-ensayo-publico-avisos`
(backend desplegado en Render, idéntico a `008a51f`).

**Estado: propuesto por Henry; pendiente de la revisión conjunta del equipo.**
Este documento no acredita aprobación de Juanjo (backend), Jhonatan (Render) ni
de la DREA, ni que el cambio esté desplegado en Render.

## 1. Contexto

El piloto en la nube genera respuestas citadas con GroqCloud
(`openai/gpt-oss-20b`, `willakuy_rag/llm/groq.py`). El equipo decidió pasar a
modelos GPT de la API de OpenAI para la generación. Recuperación, citas y
abstención no cambian: el modelo solo propone afirmaciones con identificadores
`F1…F5`, y el servidor resuelve las fuentes y valida la propuesta.

## 2. Decisión

| Aspecto | Antes (Groq) | Ahora (GPT) |
|---|---|---|
| Módulo | `willakuy_rag/llm/groq.py` | `willakuy_rag/llm/gpt.py` |
| Endpoint | `https://api.groq.com/openai/v1/chat/completions` | `https://api.openai.com/v1/chat/completions` |
| Modelo | `openai/gpt-oss-20b` (fijo) | `OPENAI_MODEL`; por defecto `gpt-4o-mini` |
| Clave | `GROQ_API_KEY` | `OPENAI_API_KEY` |
| Salida | `response_format` `json_schema` estricto | El mismo esquema estricto (`ESQUEMA_PROPUESTA`) |
| Tokens | `max_completion_tokens` 1024 | `max_completion_tokens` 1024 |
| Temperatura | (razonamiento `low`) | `0` en la familia `gpt-4*`; se omite en modelos de razonamiento (`o*`, `gpt-5`…), que solo aceptan la predeterminada |

El proveedor se elige en `willakuy_backend/piloto_nube.py` con
`WILLAKUY_LLM_PROVIDER`:

- `openai` (**predeterminado**): GPT; requiere `OPENAI_API_KEY`.
- `groq`: perfil anterior, conservado para volver atrás sin cambiar código.

Un valor desconocido o una clave ausente dejan la generación en 503
`GENERACION_NO_DISPONIBLE`; plazas, catálogo y búsqueda documental siguen
funcionando. Se mantienen una sola llamada por consulta, sin reintentos ni
redirecciones, plazo total de 20 s y tamaño máximo de respuesta de 64 KiB
(`ClienteChatCompletions`).

`gpt-4o-mini` figura entre los modelos compatibles con Structured Outputs en la
[guía oficial](https://platform.openai.com/docs/guides/structured-outputs). La
vigencia del modelo y su precio deben confirmarse en la cuenta del equipo antes
de cada ensayo; para usar otro, basta con fijar `OPENAI_MODEL`.

## 3. Configuración

Variables del servicio API (valores nunca en Git, capturas ni logs):

| Variable | Valor |
|---|---|
| `WILLAKUY_LLM_ENABLED` | `true` |
| `WILLAKUY_LLM_PROVIDER` | `openai` (u omitirla) |
| `OPENAI_API_KEY` | secreto del equipo |
| `OPENAI_MODEL` | opcional; por defecto `gpt-4o-mini` |

En local, la clave se guarda en `tecnologia/infra/.env`, que está ignorado por Git.

**Impacto en Render:** al desplegar este cambio, la API usará GPT por defecto.
Antes de desplegar, Jhonatan debe agregar `OPENAI_API_KEY` en `willakuy-api`.
Para conservar Groq temporalmente, definir `WILLAKUY_LLM_PROVIDER=groq`.

## 4. Datos y privacidad

La pregunta y hasta cinco fragmentos recuperados se envían a OpenAI, igual que
antes se enviaban a GroqCloud. Solo se usa el corpus sintético. Cargar
documentos de la DREA requiere su autorización y revisar los términos de uso y
retención de datos de la API de OpenAI. La clave no se registra: el `repr` del
cliente la oculta y los errores usan mensajes fijos.

## 5. Verificación

- `tecnologia/rag/tests/test_gpt.py`: endpoint, esquema estricto,
  temperatura por familia de modelo, abstención, errores 401/404/429/500,
  plazo, respuesta truncada, cita ajena, clave ausente y modelo inválido,
  con transporte simulado.
- `tecnologia/backend/tests/test_piloto_nube.py`: selección del proveedor
  (predeterminado, `openai`, `groq`), proveedor desconocido y 503 sin clave.
- Las pruebas con dobles no acreditan la calidad de las respuestas reales.
  La evaluación con la API real de OpenAI se registra aparte, con modelo,
  fecha, casos PN12 y resultados.

## 6. Volver atrás

Definir `WILLAKUY_LLM_PROVIDER=groq` con `GROQ_API_KEY` y reiniciar la API.
No requiere migraciones ni cambios en Flutter.
