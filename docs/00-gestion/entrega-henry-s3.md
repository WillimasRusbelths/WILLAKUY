# Entrega S3 — Henry (H1, H2, H3)

Fecha: 2026-11-10, America/Lima. Rama local: `feat/s3-h1-h3-generacion-local`, creada desde
`c90b9d9` y con `origin/main` (`6d6c4a2`) integrado por merge normal. Cambio: `sprint-03-respuestas-documentales-citadas`.

**Estado: trabajo aislado, no integrado en `main`. Probado con dobles, con recuperación real (E5 +
PostgreSQL 16/pgvector, datos sintéticos) y con una prueba real parcial de BeatAPI del 2026-11-04. La
prueba de BeatAPI sobre el recuperador real está pendiente de la clave, y el proveedor BeatAPI no ha sido
aprobado por el equipo.** Este documento no marca el checklist compartido (lo coordina Elio) ni
declara cerrado H1, H2, H3 ni el sprint. No se han atribuido revisiones o conformidades que no
consten.

## 1. Qué hay y cómo se verificó

| Tarea | Entregable | Verificación realizada | Qué falta |
|---|---|---|---|
| H1 | [`llm/perfil.json`](../../tecnologia/rag/src/willakuy_rag/llm/perfil.json) y [propuesta BeatAPI](propuesta-h1-beatapi.md) | Documental. El alias `glm-5.3-flash-free` no publica versión, digest ni licencia: quedan `null` y no se inventan | Acuerdo de Juanjo/Jhonathan sobre el proveedor; licencia, retención y términos de BeatAPI |
| H2 | `respuestas/`, `prompts/`, `llm/cliente.py`, `respuestas/adaptador.py`, `respuestas/fabrica.py` | 279 pruebas S3 con dobles solo de tests; regresión RAG completa; 24 pruebas reales con E5 + pgvector; compatibilidad con J1 y con el backend del PR #28 (§2, §4) | Integración en `main` y recorrido con DB completa (J2/I3) |
| H3 | Límites y fallos (20 s total, 2 s conexión, 64 KiB, una llamada, sin reintento, cierre) y `tests/smoke_beatapi.py` | Límites con `httpx.MockTransport`. Smoke real con BeatAPI el 2026-11-04 (tabla de §3) | Repetir el smoke con clave y recuperador real (comando en §3) |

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
### Ejecución con recuperador real (informe `smoke-beatapi-20261111T003742Z.json`)

Ejecutada por Henry desde su terminal (2026-11-11 00:37 UTC) con E5 + PostgreSQL 16/pgvector reales sobre el PDF
sintético, commit `df7399f`, árbol sin modificar, `--pausa 10`. El informe tiene SHA-256
`940d655ed94321c555d242820dccbbe9eb883509c56d0cfd36ce4fb38d3c0c61` y **no se modifica ni se sobrescribe**;
cada ejecución nueva escribe un archivo nuevo.

| Caso | Resultado | Cita / página | Modelo, `finish_reason` | Tiempo (total / LLM) | Tokens (ent./sal./total, razonamiento) |
|---|---|---|---|---|---|
| positivo-formulario | `respondida` | F1 → página 2 | `glm-5.3-flash-free`, `stop` | 11,188 s / 10,969 s | 393 / 192 / 585 (152) |
| negativo-correo | **error `proveedor_limitado` (429)** | — | sin datos | 1,578 s / 1,359 s | sin datos |

- **Caso positivo — revisión.** La afirmación «Para postular se requiere el formulario DEMO-A, junto con una copia
  del diploma.» cita F1 (página 2), cuyo pasaje completo de 180 caracteres dice «Para postular se requiere el
  formulario DEMO-A y una copia del diploma.» Está **respaldada** por ese pasaje. La revisión la hizo el
  **asistente de IA, no una persona ni el equipo**; el informe sigue marcando `revision_semantica: "no
  realizada"`. Detalle en `.artifacts/s3/henry/20261110/revision-positivo-smoke-20261111T003742Z.md`.
  Una afirmación no estima fidelidad general (EL2).
- **Caso negativo — resultado separado.** El 429 se conserva como **error del proveedor**: no es una abstención
  ni cuenta como `sin_evidencia`. Hizo una sola llamada, sin reintento. Es el segundo 429 del mismo caso (el
  primero fue el 2026-11-04); ambos ocurrieron tras una pausa corta entre casos (10 s en esta ejecución) y la
  repetición aislada tras ≥65 s respondió bien el 2026-11-04. Eso sugiere, sin demostrar, un límite de tasa del
  plan gratuito; la causa no está determinada y no hay metadatos del proveedor.
### Segunda ejecución: solo el caso negativo (informe `smoke-beatapi-20261111T005213Z.json`)

Ejecutada por Henry desde su terminal (2026-11-11 00:52 UTC, commit `22ab3dd`, árbol sin modificar), con
recuperador real y BeatAPI, informe nuevo con SHA-256 `d57af4313cb5e1d4b527ee13aeeafeea9f59a11ce6f8e62c93db52df7215fb4d`.
Los dos informes se conservan sin cambios y ninguno contiene la clave (búsqueda de `bearer`, `authorization`, `api key`
y patrones `sk-`: sin coincidencias; el ejecutor además aborta si el texto del informe contuviera la clave).

| Caso | Resultado | Modelo, `finish_reason` | Tiempo (total / LLM) | Tokens (ent./sal./total, razonamiento) |
|---|---|---|---|---|
| negativo-correo | **`sin_evidencia`**, sin afirmaciones ni fuentes, estructura esperada cumplida | `glm-5.3-flash-free`, `stop` | 31,281 s / 5,812 s | 395 / 132 / 527 (119) |

El modelo devolvió `{"sin_evidencia": true, "afirmaciones": []}` y la validación estricta la aceptó. La revisión
semántica **no se realizó**; que sea una abstención correcta (el corpus sintético no trae ningún correo) es una
lectura del asistente, no del equipo. Resumen de ambas ejecuciones con el recuperador real:

| Ejecución | Alcance | Casos | Resultado |
|---|---|---|---|
| `…20261111T003742Z` (pausa 10 s) | Todos los casos, recuperador real | positivo, negativo | positivo `respondida` (respaldada, ver arriba); negativo **429** `proveedor_limitado` |
| `…20261111T005213Z` | Solo el negativo, recuperador real | negativo | `sin_evidencia` |

Entre las dos ejecuciones el mismo caso negativo falló con 429 y luego respondió: una muestra de dos no permite
fijar la causa ni la tasa de fallos del proveedor.

**Dónde se consumió el tiempo (t_total = 31,281 s frente a 5,812 s del LLM).**

- `segundos_total` se mide en `ejecutar_caso` alrededor de `ServicioRespuesta.responder` e incluye normalización,
  recuperación, evidencias, prompt, llamada al LLM y validación. **No incluye** el proceso, la construcción del
  recuperador, la ingesta ni lo que el ejecutor imprime como «Recuperador real preparado e ingesta».
- El informe de las 00:52 no desglosaba la recuperación, así que la causa se **midió después** (sin llamar al LLM) en
  procesos nuevos con la misma base y el mismo corpus sintético, y quedó en
  `.artifacts/s3/henry/20261110/medicion-etapas-recuperador.json`:

| Etapa (3 procesos nuevos) | Tiempo |
|---|---|
| Carga perezosa de E5 en la primera búsqueda (sin preparar) | 23,1 s y 22,5 s |
| `Retriever.preparar()` (el backend lo ejecuta al arrancar) | 21,4 s |
| Codificar la consulta con el modelo ya cargado / SQL pgvector | 0,05–0,2 s / 0,08–0,09 s |
| Búsqueda completa en caliente | 0,20–0,24 s |
| Construir el recuperador (verifica el manifiesto) / ingesta ya existente | 0,9–1,0 s / 0,1 s |

  La ingesta de esa corrida resultó «existente», así que no cargó E5 y la primera búsqueda lo cargó dentro de
  `segundos_total`. Es coherente con la diferencia (31,281 − 5,812 = 25,469 s) y con una ejecución con LLM
  simulado en la que el total fue 26,2 s con 0,3 s de LLM. En la primera ejecución (00:37) el positivo tardó solo
  0,22 s fuera del LLM porque la ingesta inicial ya había cargado el modelo. **Quedan ~1,5–2 s de la ejecución real
  sin atribuir** (hay variación entre cargas de 21 a 23 s y no se midió por etapas en ella).

**Cambio en el smoke** (defecto de medición de mi módulo de pruebas, con tests): con `--recuperador real` ahora se
llama a `preparar()` antes de los casos —como el arranque del backend— y se informa aparte en
`preparacion_fuera_de_los_casos`; cada caso añade `segundos_recuperacion` y `segundos_otros`, y el informe incluye
una definición de la medición. Comprobado con el recuperador real y LLM simulado: preparación 21,7 s fuera de los
casos y caso de 0,55 s (0,31 s LLM, 0,24 s recuperación). **No se cambió ningún límite.**

**Frente a los presupuestos propuestos.**

| Presupuesto | Valor | Esta medición | Lectura |
|---|---|---|---|
| Transporte LLM (total) | 20 s | 5,8 s y 11,0 s (positivo) | Dentro, en dos muestras |
| Operación API (recuperación + LLM, 25 s) | 25 s | 31,3 s en el smoke | **No comparable**: el smoke no aplica ese plazo y su total incluía una carga de E5 que la API hace al arrancar. Sin esa carga serían ~5,8 s + 0,2 s. El plazo real **no está comprobado** |
| Flutter (POST) | 30 s | — | Sin medición: no hay API integrada ni cliente en este smoke |

Riesgos que quedan para J2/I3: (a) el primer POST tras un arranque o reinicio, antes de que termine `preparar()`
(~21 s medidos), depende de cómo el backend responda mientras E5 no esté listo; (b) tras un reinicio, el
plazo de 25 s debe medirse en la API integrada, separando preparación y latencia; (c) el proveedor gratuito
tuvo un 429 en dos de tres intentos del caso negativo. Cada cifra es de un solo equipo y pocas muestras.

Comando para repetir un caso (desde la terminal de Henry, con `BEATAPI_API_KEY` ya exportada):

```bash
bash .artifacts/s3/henry/ejecutar-smoke-real.sh --caso negativo-correo
```

- **Contexto previo (2026-11-10, antes de las dos ejecuciones anteriores):** no se hizo el smoke con BeatAPI: `BEATAPI_API_KEY` no está definida en la sesión
  (se comprobó solo su presencia, en proceso y en el entorno de usuario, nunca su valor). Comando exacto para
  ejecutarlo después, con la clave definida solo en la terminal (`export BEATAPI_API_KEY=…` sin escribirla en
  archivos), con recuperación **real** y una pausa que respete los límites del proveedor:

  ```bash
  # DB propia terminada en _test, migrada hasta 0002_corpus_rag, y E5 descargado (ver §4)
  export RAG_TEST_DATABASE_URL='postgresql+psycopg://USUARIO:CLAVE_LOCAL@127.0.0.1:PUERTO/BASE_test'
  export RAG_TEST_MODEL_MANIFEST="$HOME/.cache/willakuy/e5/willakuy-model.json" HF_HUB_OFFLINE=1
  PYTHONPATH="$TMP/httpx_pkg" tecnologia/rag/.venv/Scripts/python.exe     tecnologia/rag/tests/smoke_beatapi.py --recuperador real --pausa 10
  ```

  **Segundo intento (2026-11-10, tarde):** la clave seguía ausente (proceso, usuario y máquina), así que no se
  hizo ninguna llamada. Quedó preparada la base persistente `willakuy_henry_s3_smoke_test` (PostgreSQL
  16.12/pgvector 0.8.1 en el contenedor propio `willakuy-henry-s3-pg`, tablas `rag_*` migradas) y un lanzador
  local no versionado, `.artifacts/s3/henry/ejecutar-smoke-real.sh`, que arranca el contenedor, fija las
  variables de §4 y ejecuta el smoke con `--recuperador real --pausa 10`; sin clave sale con código 2.

  Sin `--recuperador real` usa los fragmentos sintéticos de siempre. Una llamada por caso, sin reintentos; si
  el proveedor devuelve 429 se detiene y lo registra como resultado.

## 4. Entorno y prueba real con PostgreSQL/pgvector y E5 (2026-11-10)

Preparado de forma aislada, con las versiones y mecanismos fijados por el proyecto:

| Recurso | Estado |
|---|---|
| Docker Desktop | Iniciado (29.2.1). Contenedores ajenos existentes no se tocaron |
| PostgreSQL | Contenedor propio `willakuy-henry-s3-pg`: imagen `pgvector/pgvector:0.8.1-pg16` por el digest de `compose.yaml`; PostgreSQL 16.12 y extensión `vector` 0.8.1; solo en `127.0.0.1:55432`, contraseña aleatoria fuera del repositorio. El PostgreSQL 18 local no se usó |
| E5 | `willakuy-rag descargar-modelo` (`intfloat/multilingual-e5-small`, revisión fijada `614241f6…`, MIT) con verificación de hashes, en `~/.cache/willakuy/e5`, fuera de Git |
| Entorno Python | `tecnologia/rag/.venv` de Henry (versiones idénticas a las del paquete: torch 2.8.0+cpu, transformers 4.57.1, sentence-transformers 5.1.1…) más `httpx==0.28.1` temporal fuera del repositorio |
| Clave BeatAPI | No definida |
| `uv` | No está en PATH; el runner global `tecnologia.infra.test_python` no se usó (exige además dependencias del backend). Se reutilizó `temporary_databases` del proyecto para crear/borrar bases `*_test` |
| LLM local | No se instaló ni descargó ninguno |

Resultados:

| Prueba | Resultado |
|---|---|
| Las 24 pruebas `postgres`/`real_model` de `tecnologia/rag/tests` (E5 CPU y pgvector reales, base temporal propia) | **24 aprobadas**, 151 s. Salida: `.artifacts/s3/henry/20261110/rag-postgres-e5-real.txt` |
| Recuperador **real** (PDF sintético ingerido, E5 + pgvector) → `ServicioRespuesta` y → `ServicioGeneracion.responder(fuentes numeradas)` con proveedor LLM **simulado** | respondida con F1 = página 2 por ambos caminos; abstención con fuentes vacías. Los fragmentos reales (siete claves) pasan la validación de J1 incluida `fuente_url`. Carga de E5 + ingesta: 56,7 s en frío. Salida: `.artifacts/s3/henry/20261110/retriever-real-llm-simulado.txt` |

Lo que **no** está probado: el recorrido con BeatAPI real sobre el recuperador real (falta la clave),
la fidelidad semántica (EL2) y el backend real con la DB completa (J2/I3). Observación de seguridad local:
el PostgreSQL 18 de Windows escucha en `0.0.0.0:5432`; confirmar que el equipo no está expuesto.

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
| `pytest tecnologia/rag/tests -m "not postgres and not real_model"` | **409 aprobadas** tras el merge con `main` y la mejora de medición del smoke, 24 deseleccionadas (las reales, abajo) |
| `pytest … -m 'postgres or real_model'` (E5 + pgvector reales) | **24 aprobadas** (§4) |
| Backend PR #28 + integración temporal | **41 aprobadas** (copia temporal, §2) |
| Salida del adaptador frente a los ejemplos `respondida` y `sin_evidencia` de `contrato.openapi.json` (J1) | idéntica |
| `ruff check` y `ruff format --check` sobre archivos de S3 | sin hallazgos / 17 formateados |

No se ejecutaron Flutter, la aceptación de S2 ni la suite del backend con DB completa: este cambio no
toca esos recorridos.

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
- **Henry:** repetir el smoke con clave y `--recuperador real` (§3); revisión conjunta del equipo antes de integrar.
- **Git:** commits locales sin publicar (`cec91d2` y el merge normal de `origin/main`); sin push.
