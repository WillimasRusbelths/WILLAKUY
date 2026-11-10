# Entrega S3 — Henry (H1, H2, H3)

Fecha: 2026-11-10, America/Lima. Rama local: `feat/s3-h1-h3-generacion-local`, creada desde
`c90b9d9` (`main` remoto avanzó a `6d6c4a2`). Cambio: `sprint-03-respuestas-documentales-citadas`.

**Estado: trabajo aislado, probado con dobles y con una prueba real parcial de BeatAPI. No está
integrado, no hay prueba con PostgreSQL/pgvector ni E5 reales, y el proveedor BeatAPI no ha sido
aprobado por el equipo.** Este documento no marca el checklist compartido (lo coordina Elio) ni
declara cerrado H1, H2, H3 ni el sprint. No se han atribuido revisiones o conformidades que no
consten.

## 1. Qué hay y cómo se verificó

| Tarea | Entregable | Verificación realizada | Qué falta |
|---|---|---|---|
| H1 | [`llm/perfil.json`](../../tecnologia/rag/src/willakuy_rag/llm/perfil.json) y [propuesta BeatAPI](propuesta-h1-beatapi.md) | Documental. El alias `glm-5.3-flash-free` no publica versión, digest ni licencia: quedan `null` y no se inventan | Acuerdo de Juanjo/Jhonathan sobre el proveedor; licencia, retención y términos de BeatAPI |
| H2 | `respuestas/`, `prompts/`, `llm/cliente.py`, `respuestas/adaptador.py`, `respuestas/fabrica.py` | 248 pruebas con dobles solo de tests; 349 en la regresión RAG sin DB/E5; compatibilidad con el backend del PR #28 (§2) | Ejecución con PostgreSQL/pgvector y E5 reales; integración en `main` |
| H3 | Límites y fallos (20 s total, 2 s conexión, 64 KiB, una llamada, sin reintento, cierre) y `tests/smoke_beatapi.py` | Límites con `httpx.MockTransport`. Smoke real con BeatAPI el 2026-11-04 (tabla de §3) | Repetir el smoke (hoy no hay clave en la sesión) y la corrida con DB/E5 |

Las pruebas con dobles verifican estructura, orquestación, límites y manejo de errores. **No
acreditan respaldo semántico**, compatibilidad con otro proveedor ni aceptación del sprint (EL2 evalúa
la fidelidad).

## 2. Ajuste al contrato J1 y al backend (PR #28)

El [contrato J1](../api/respuesta-documental-interface.md) está en `main` (`6d6c4a2`). El backend de
J2 es el [PR #28](https://github.com/WillimasRusbelths/WILLAKUY/pull/28) (borrador, `57890b6`, no
fusionado). Diferencia encontrada: el backend **recupera, deduplica y numera** las fuentes y espera
`async responder(consulta, fuentes: list[dict]) -> dict` y `async cerrar()`, mientras que mi
`ServicioRespuesta` recuperaba por sí mismo y devolvía un dataclass. Cambios:

- `generar_desde_fuentes` (en `servicio.py`) es el núcleo común. `ServicioRespuesta(retriever,
  generador)` se conserva y delega en él.
- `ServicioGeneracion` (`adaptador.py`) cumple la forma del backend. Valida que cada fuente tenga
  exactamente las siete claves de `FuenteRespuesta`, IDs `F1…F5` únicos, versión SHA-256, página ≥ 1 y
  URL HTTP(S); sin fuentes no invoca al proveedor; devuelve solo las fuentes citadas, copiadas del mapa
  recibido; `cerrar()` es idempotente.
- `GeneracionAgotada` hereda de `GeneracionError` y de `TimeoutError`, porque el backend responde 504
  solo ante `TimeoutError` y 503 ante cualquier otra excepción.
- **Defecto corregido en `fuente_url`.** La validación original solo exigía el prefijo `http://` o
  `https://`, y aceptaba `https://`, `https://usuario:clave@host/…`, URLs con espacios y puertos
  inválidos, contra J1. Ahora `url_fuente_valida` aplica el criterio del backend (`validar_fuente`) y
  el patrón OpenAPI: esquema HTTP(S) en minúsculas, host, sin credenciales ni espacios, puerto
  válido. Se usa tanto al validar fragmentos recuperados como las fuentes numeradas que entrega el
  backend. 31 pruebas nuevas en `test_respuestas_url.py`; contraste con el validador del PR #28 sobre
  los mismos 30 ejemplos: sin diferencias.
- `crear_servicio_generacion()` es una fábrica sin argumentos (la firma que acepta el backend) que lee
  `WILLAKUY_LLM_BASE_URL`, `WILLAKUY_LLM_MODEL` y `WILLAKUY_LLM_API_KEY`. No hay valores por defecto y los
  errores nombran variables, nunca valores.

Verificación contra el backend real (copia temporal del PR #28 exportada con `git archive`, sin tocar mis
ramas): 6 pruebas que ejercitan HTTP → backend → `ServicioGeneracion` → `ClienteChatCompletions` con
`httpx.MockTransport`, validadas con el esquema OpenAPI del PR, más las 35 del PR: **41 aprobadas**. Cubre
200 respondida, 200 abstención, 429 del proveedor → 503 con fuentes, timeout → 504 con fuentes, cita falsa
→ 503 sin texto del modelo, y que el prompt no contiene la clave. La prueba está en
`.artifacts/s3/henry/20261110/test_integracion_backend_pr28.py` (ignorado por git); no se añade al
repositorio porque pertenece al backend de Juanjo.

### Decisiones que necesitan confirmación (no son decisión mía)

1. **Timeout del proveedor → 504** (hoy implementado así). J1 admite también leerlo como «fallo del LLM» → 503.
2. **429 del proveedor → 503**, distinto del 429 `GENERACION_OCUPADA` del cupo del backend.
3. **Nombre de la fábrica y de las variables `WILLAKUY_LLM_*`** (propuesta; J1 dice que no fija un nombre).
4. **Preflight de I2 (PR #26)** acepta solo URL loopback y habla con la API nativa de Ollama: no sirve para
   BeatAPI (HTTPS externo). El cliente sí sirve para Ollama local vía su endpoint compatible
   (`http://127.0.0.1:11434/v1`), pero eso **no se ha probado**. Hay que decidir proveedor antes de I3.
5. **Perfil D1 (8192/0) frente a I1 (2048/0,1)** sigue sin conciliar; con BeatAPI la ventana es del proveedor.

## 3. Pruebas reales con BeatAPI (2026-11-04, corpus sintético, retriever controlado)

Informes locales (ignorados por git) en `.artifacts/s3/henry/`. Commit base `c90b9d9`.

| Caso | Resultado | Tiempo | Tokens (ent./sal./total) |
|---|---|---|---|
| positivo-formulario | respondida con F2, página 2 | 5,531 s | 322 / 122 / 444 |
| negativo-correo, intento 1 | **error `proveedor_limitado` (429)** | 0,89 s | sin datos |
| negativo-correo, intento 2 (~7 min después) | `sin_evidencia` | 8,078 s | 324 / 97 / 421 |

- El 429 se conserva como resultado; no se reintentó automáticamente y su causa no se determinó.
- Modelo devuelto: `glm-5.3-flash-free`; `finish_reason=stop`. La revisión de respaldo la hizo el asistente
  leyendo informes y fragmentos: **no es revisión del equipo**; el ejecutor marca `revision_semantica: "no realizada"`.
- **Incidencia (resultado separado).** Una versión previa del test del smoke dejó pasar el cliente real con
  la clave *sintética* de los tests y salieron solicitudes a `https://api.beatapi.io/v1` (hasta 11 por
  inferencia del código; solo se observó una, rechazada por clave inválida). Contenían fragmentos sintéticos,
  nunca la clave real ni documentos reales. Corregido: el fixture impone el transporte simulado y se
  verificó con un proxy muerto. La cifra exacta no se puede recuperar.
- **Hoy (2026-11-10) no se repitió el smoke:** `BEATAPI_API_KEY` no está definida en la sesión (comprobado
  solo su presencia, nunca su valor). Para repetirlo, desde su terminal:
  `BEATAPI_API_KEY=… PYTHONPATH="$TMP/httpx_pkg" tecnologia/rag/.venv/Scripts/python.exe tecnologia/rag/tests/smoke_beatapi.py`.

## 4. Entorno para la prueba con PostgreSQL/pgvector y E5 (2026-11-10)

| Recurso | Estado |
|---|---|
| Docker | Instalado; el daemon no corre (`dockerDesktopLinuxEngine` ausente) |
| pgvector | PostgreSQL 18 local (puerto 5432) sin `vector`; el proyecto usa pgvector sobre PostgreSQL 16 |
| E5 | Sin manifiesto ni caché; `RAG_MODEL_MANIFEST` y `RAG_TEST_MODEL_MANIFEST` sin definir |
| Variables de DB | `WILLAKUY_TEST_ADMIN_URL` sin definir; `tecnologia/infra/.env` no existe |
| Clave BeatAPI | No definida |
| `uv` | No está en PATH; se usó `pip` para dependencias temporales |
| `.venv` raíz | Sin dependencias; `tecnologia/rag/.venv` tiene numpy/psycopg/torch/pytest, no `httpx` |

Por tanto, **la prueba real acotada con PostgreSQL/E5 no se ejecutó**. No se descargó el modelo E5 (unos
GB), no se arrancó Docker ni se instaló ningún LLM. Observación de seguridad local: PostgreSQL 18 escucha en
`0.0.0.0:5432`; confirmar que el equipo del integrante no está expuesto.

## 5. `httpx` como dependencia runtime (para Juanjo; no aplicado)

Hoy `httpx` solo está en grupos `dev` (raíz `==0.28.1`; backend `>=0.28,<1`). `llm/cliente.py` lo importa
al construir el cliente, así que un entorno sin dev falla con `RagUnavailableError` (comportamiento
intencional: no se omite en silencio). Propuesta, para el PR de Juanjo (J3) y sin tocar manifiestos aquí:

```diff
# tecnologia/rag/pyproject.toml  [project].dependencies
   "torch==2.8.0",
+  "httpx==0.28.1",
 ]
```

Comprobado en una copia temporal de `main` con `uv 0.13.7`: `uv lock --check` pasa a fallar hasta regenerar
y `uv lock` resuelve 88 paquetes. El diff esperado en `uv.lock` son **dos líneas** (`willakuy-rag` depende
de `httpx` y su `specifier = "==0.28.1"`). Esa versión de `uv` añadió además seis URLs de wheels de
`lazy_object_proxy` (metadatos de otra versión de `uv`): Juanjo debe regenerar con la versión del
proyecto y descartar esa deriva. Diff completo: `.artifacts/s3/henry/20261110/httpx-uv-lock.diff`.

## 6. Pruebas y reproducción

Desde la raíz, con `httpx==0.28.1` instalado fuera del repositorio (`pip install --target "$TMP/httpx_pkg"`):

```bash
PYTHONPATH="$TMP/httpx_pkg" tecnologia/rag/.venv/Scripts/python.exe -m pytest \
  tecnologia/rag/tests/test_respuestas_validacion.py tecnologia/rag/tests/test_respuestas_servicio.py \
  tecnologia/rag/tests/test_respuestas_cliente.py tecnologia/rag/tests/test_respuestas_adaptador.py \
  tecnologia/rag/tests/test_respuestas_url.py tecnologia/rag/tests/test_smoke_beatapi.py -q
```

| Comando | Resultado |
|---|---|
| Suite anterior (línea base, antes de los cambios) | 217 aprobadas |
| Suite S3 anterior más `test_respuestas_adaptador.py` | 248 aprobadas |
| Con `test_respuestas_url.py` (corrección de `fuente_url`) | **279 aprobadas** |
| `pytest tecnologia/rag/tests -m "not postgres and not real_model"` | **380 aprobadas**, 24 deseleccionadas (requieren PostgreSQL/E5) |
| Backend PR #28 + integración temporal | **41 aprobadas** (copia temporal, §2) |
| `ruff check` y `ruff format --check` sobre archivos de S3 | sin hallazgos / 17 formateados |

No se ejecutaron las 24 pruebas `postgres`/`real_model`, ni Flutter, ni la aceptación de S2, porque este
cambio no toca esos recorridos y faltan los recursos de §4.

## 7. Estado frente a los demás avances (solo lectura, sin atribuir aprobaciones)

| Rama / PR | Relevancia para H | Solape de archivos con mi trabajo |
|---|---|---|
| `main` `6d6c4a2` (J1 #27, evaluador de Elio #24) | Contrato y evaluador ya integrados | Ninguno |
| #28 J2 backend (borrador) | Define la frontera de §2 | Ninguno |
| #26 I2 runner / #25 I1 evidencia | Preflight solo Ollama loopback (§2, punto 4) | Ninguno |
| #29 W1-W3 Flutter | Consume solo el HTTP de J1 | Ninguno |

El evaluador de Elio consume una captura (`contexto` F1–F5 efectivamente enviado, salida D2); `ServicioGeneracion`
no la exporta hoy. Falta una instrumentación del runner (EL2/I3) que registre el contexto enviado; se coordina
con Elio, no se inventa aquí.

## 8. Pendientes y coordinación

- **Juanjo:** fusionar o rebasar J2 con el adaptador de §2, confirmar las decisiones 1–3 y declarar `httpx` (§5).
- **Jhonathan:** decidir proveedor (BeatAPI externo u Ollama local) y adaptar el preflight de I2/I3.
- **Elio:** conectar la captura de EL2 con `contexto` enviado; el checklist lo actualiza al contrastar evidencia.
- **Williams:** sin cambio de contrato.
- **Henry:** repetir el smoke con clave en su terminal; ejecutar la corrida con PostgreSQL/pgvector y E5 cuando
  Docker y el modelo estén disponibles; revisión conjunta del equipo antes de integrar.
- **Git:** la rama no tiene commits propios; todos los cambios están sin confirmar. Integrar `origin/main` no
  genera conflictos de archivos, pero no se ha fusionado: requiere confirmación.
