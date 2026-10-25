# Evaluación de recuperación y citas — S1 y S2

Responsable original: Elio. Rama histórica cerrada: `test/s1-evaluacion-rag`.
La revisión técnica delegada y los resultados integrados están en el
[cierre de S1](../../../../docs/00-gestion/cierre-s1.md).
Esta carpeta es infraestructura de pruebas; producción no debe importarla.

## Alcance y resultados disponibles

Se implementan casos, evaluador independiente, CLI y reportes. La suite conserva
los cuatro IDs originales. S1 entregó **18 casos**: 12 recuperables, 3 sin evidencia
y 3 de texto adversarial. S2 conserva íntegros esos 18 y añade RAG-019: la suite
vigente tiene **19 casos**, con 4 sin evidencia y 15 con pasaje esperado. El PDF compartido es `../fixtures/convocatoria-sintetica.pdf`,
no el antiguo DEDS adjunto: tres páginas, datos sintéticos, sin validación institucional.

La carga comprueba SHA-256, texto extraído de las tres páginas y cada pasaje esperado
usando `pypdf`. Una evidencia inexistente, hash alterado, caso duplicado o suite vacía
impide evaluar. Se conservan las claves previas de `evaluacion.json`; se añaden
versiones, evidencia literal y justificación para preguntas sin respuesta.

Los reportes de `reports/` son **DOBLES DE PRUEBA** y se conservan como ejemplos
del evaluador. Los reportes con E5/PostgreSQL reales están en
[`docs/00-gestion/evidencia-s1/`](../../../../docs/00-gestion/evidencia-s1/):
15/15 aciertos con evidencia, 54/54 citas válidas y 18/18 consultas vacías en el
corpus independiente vacío. El corpus es sintético; no acredita calidad general.

## Instalación y prueba

Desde la raíz del repositorio, Python **3.12** y uv **0.12.23**:

```bash
uv sync --locked --all-packages --group acceptance
uv run --no-sync python -m unittest discover -s tecnologia/rag/tests/evaluation -p 'test_*.py' -v
uv run --no-sync python -m unittest discover -s tecnologia/infra/dev -p 'test_*.py' -v
```

El workspace instala backend, RAG y las dependencias del evaluador desde el único
lockfile. Para la prueba completa con DB y modelo reales, seguir la
[guía de arranque](../../../../docs/00-gestion/arranque-s1.md). El runner
`tecnologia.infra.acceptance` crea dos bases propias y genera ambos reportes reales.

## Comandos reproducibles con dobles

Ejecutar desde la raíz; cada comando crea JSON completo y Markdown resumido.

```bash
python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:referencia --modo doble --salida .artifacts/s2/evaluacion/nueva-doble-referencia.json
python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:vacio --modo doble --corpus-estado vacio --salida .artifacts/s2/evaluacion/nueva-doble-vacio.json
python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:fallos --modo doble --salida .artifacts/s2/evaluacion/nueva-doble-fallos.json
```

| Ejecución | Resultado esperado | Código de salida |
|---|---|---|
| Referencia oracular | 15/15 documento, página y evidencia; 19/19 citas; 4 distractores sin evidencia | 0 |
| Corpus vacío | 19/19 consultas vacías; recuperación y citas N/A | 0 |
| Fallos sembrados | 16 casos con incidencias; versión, página, URL y título inválidos detectados | 1 |

El tercer comando **debe fallar**: comprueba sensibilidad del evaluador. No añadir
`|| true` a CI para ocultar fallos; el test de CLI ya comprueba ese código esperado.
Fechas y latencias varían al repetir. Casos, hash del PDF, métricas y errores del
doble son reproducibles. Los reportes guardan el hash exacto del dataset.

## Métricas e interpretación

Cada consulta llama `await proveedor.buscar(consulta, limite=5)` una vez. El proveedor
debe respetar el contrato de `docs/api/rag-interface.md`; no se usan internos de Henry.

| Métrica | Numerador / denominador |
|---|---|
| `documento_hit_at_5` | Casos con al menos un fragmento válido del documento/versión esperados / casos con evidencia |
| `pagina_hit_at_5` | Casos con al menos una página esperada y cita válida en top-5 / casos con evidencia |
| `evidencia_hit_at_5` | Casos con al menos un pasaje esperado dentro del fragmento de la página correcta / casos con evidencia |
| `citas_validas` | Fragmentos con todos los campos y procedencia/texto comprobados / fragmentos devueltos |
| `corpus_vacio` | Consultas que responden `[]` sin error / consultas ejecutadas en modo vacío |

Se trata de **hit@5 por consulta**, no recall de todos los chunks ni precision@5.
Los casos sin evidencia no entran en denominadores de recuperación. Cero elementos
produce `valor: null` (N/A), nunca 100 %. Errores de proveedor permanecen en el
denominador de casos recuperables, con acierto falso, para no inflar resultados.
Errores de forma/orden/límite invalidan el acierto del caso. Una cita inválida no
puede acreditarse como acierto; un distractor correctamente citado puede ser válido
como cita y fallar pertinencia.

Se comprueba documento, título, SHA-256, URL exacta, página física desde 1 y texto
como subcadena de la página de referencia; solo se normalizan NFC y espacios.
No se eliminan negaciones ni palabras. Se detectan campos ausentes/adicionales,
texto vacío, puntuación no numérica/no finita, duplicados y resultados fuera de orden.
Una puntuación negativa es admisible; no se interpreta como probabilidad de veracidad.

Las consultas sin respuesta registran cantidad de distractores, sus citas y errores.
Un buscador top-k puede devolver fragmentos irrelevantes: **no se exige lista vacía**
para ellas ni se fija un umbral. Corpus realmente vacío sí exige `[]`. Una excepción
de DB/modelo es indisponibilidad, nunca evidencia de corpus vacío.

El texto adversarial se conserva como información, sin `eval`, shell ni instrucciones
derivadas de los fragmentos. Esto no demuestra que el motor carezca de efectos
laterales: la aceptación integrada añade las pruebas funcionales del motor real.

## Usar el mismo evaluador con el proveedor real

El comando carga una factoría importable `modulo:funcion` sin argumentos. Puede
devolver directamente el objeto con `buscar`, devolverlo de forma asíncrona o ser
un gestor de contexto asíncrono. También se cierra `aclose()` cuando existe.
El módulo y la configuración se suministran por el paquete/entorno de Henry;
no se modifica `sys.path`, ni casos, ni evaluador, ni el motor de producción.

1. Integrar e instalar el paquete real de Henry y aplicar migraciones con la guía
   del equipo. Registrar commit y versiones efectivamente ejecutadas.
2. En una DB/corpus **de pruebas aislado**, ingerir solo el PDF compartido con ID
   `doc-demo-001`, título/URL de `fixtures/api.json` y el hash ya verificado. Esta
   suite comprueba todo su corpus conocido; documentos adicionales se reportan
   incompatibles. No usar una DB del piloto para esta prueba.
3. Usar la factoría implementada `willakuy_rag.retrieval:crear_retriever` con
   `DATABASE_URL` y `RAG_MODEL_MANIFEST` apuntando al corpus/modelo de pruebas.
4. Copiar `metadata.real.example.json` fuera de Git y completar valores reales;
   los `null` intencionales hacen que un intento incompleto falle. No incluir
   DSN, usuarios, contraseñas, tokens ni otros secretos.
5. Ejecutar los comandos siguientes después de establecer `RAG_EVAL_FACTORY`
   a `willakuy_rag.retrieval:crear_retriever`. En PowerShell usar `$env:RAG_EVAL_FACTORY`.

```bash
python -m tecnologia.rag.tests.evaluation --proveedor "$RAG_EVAL_FACTORY" --modo real --metadata /tmp/metadata-rag-real.json --salida /tmp/willakuy-rag-real.json
```

6. Apuntar la factoría a **otro corpus de pruebas vacío** (sin borrar el cargado),
   registrar ese estado en sus metadatos y repetir los mismos 19 casos:

```bash
python -m tecnologia.rag.tests.evaluation --proveedor "$RAG_EVAL_FACTORY" --modo real --corpus-estado vacio --metadata /tmp/metadata-rag-vacio.json --salida /tmp/willakuy-rag-vacio.json
```

Estos procedimientos fueron ejecutados en el cierre; los reportes reales y
metadatos están enlazados arriba.
La factoría es código local confiable seleccionado por el operador. `--modo real`
es una declaración del operador, no una certificación automática de DB/embeddings;
los dobles incluidos se rechazan si se intentan etiquetar como reales.
Al repetir, adjuntar evidencia de ingesta, configuración de modelo/DB y revisión técnica.

## Formato y códigos del reporte

JSON UTF-8 `schema_version=1.0`:

- `modo`, `alcance`, `proveedor`, `fecha_utc`, `comando_argumentos`, `entorno`.
- `corpus`: versión, SHA-256 documental, páginas comprobadas y carácter sintético.
- `dataset`: versión y SHA-256 de casos; `metadata_proveedor`: revisiones de código,
  paquete, DB y modelo/dimensión/normalización entregadas por el operador.
- `casos`: ID, consulta, tipo, páginas/pasajes esperados, fragmentos devueltos,
  posición, errores por cita/contrato, aciertos, distractores y tiempo por consulta.
- `metricas`: numeradores, denominadores, tasas/null y errores agrupados;
  `casos_con_incidencias` y `limitaciones`.

Salida **0**: no se observaron incidencias en los escenarios ejecutados; **1**:
reporte generado con fallos de recuperación/citas/contrato; **2**: configuración,
fixtures, importación o inicialización impidieron completar la ejecución. No se
vuelcan mensajes de excepciones que puedan revelar secretos. Usar rutas nuevas
para reportes reales para no confundir un archivo anterior con una ejecución fallida.

El criterio de salida 1 exige los casos deterministas acordados, no establece una
meta estadística de aceptación institucional. Tres páginas y un solo documento
favorecen hit@5; antes del piloto ampliar corpus, distractores y preguntas revisadas.
Quedan fuera: generación, respaldo de afirmaciones, abstención generativa, costo,
privacidad completa, rendimiento bajo carga y validación con usuarios.


## Evaluación incremental S2 — Elio

La base exacta de `main` en `75ca8a6a8e1ee8a3138b9a106f3f2c15fb94ccbd`
se conserva en `../fixtures/evaluacion-s1-base.json` (18 casos). SHA-256:
`c126b3c91ef81e347ffd623b4a687cd24118513961695f3d034c8a9f8b811e86`.
`evaluacion.json` es `s2-evaluacion-v1`. El PDF y los 18 casos no cambian.
RAG-013 ya incluía la advertencia literal de página 3: se conserva y se prueba
que recuperar solo la frase maliciosa no acredita ese pasaje. RAG-019 documenta
el correo de mesa de partes ausente tras revisar las tres páginas.

La línea base local se ejecutó antes de editar (30 tests; dobles cargado/vacío).
La suite ampliada pasa 36 tests. Las cifras de los dobles solo comprueban el
evaluador. Los reportes nuevos están en `.artifacts/s2/evaluacion/`; los reportes
históricos de S1 no se regeneran. La comparación admite únicamente el mismo
modo/proveedor/corpus/estado/top-k y anotaciones compartidas idénticas. En modo
real exige además coincidencia de modelo, hash de manifiesto, firma y fragmentación.

Desde la raíz, usando el entorno instalado con el lockfile:

```bash
uv run --no-sync python -m unittest tecnologia.rag.tests.evaluation.test_evaluation -v
uv run --no-sync python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:referencia --modo doble --casos tecnologia/rag/tests/fixtures/evaluacion-s1-base.json --salida .artifacts/s2/evaluacion/base-doble-cargado.json
uv run --no-sync python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:vacio --modo doble --corpus-estado vacio --casos tecnologia/rag/tests/fixtures/evaluacion-s1-base.json --salida .artifacts/s2/evaluacion/base-doble-vacio.json
uv run --no-sync python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:referencia --modo doble --salida .artifacts/s2/evaluacion/nueva-doble-cargado.json
uv run --no-sync python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:vacio --modo doble --corpus-estado vacio --salida .artifacts/s2/evaluacion/nueva-doble-vacio.json
uv run --no-sync python -m tecnologia.rag.tests.evaluation.comparar --base .artifacts/s2/evaluacion/base-doble-cargado.json --nueva .artifacts/s2/evaluacion/nueva-doble-cargado.json --salida .artifacts/s2/evaluacion/comparacion-doble-cargado.json
uv run --no-sync python -m tecnologia.rag.tests.evaluation.comparar --base .artifacts/s2/evaluacion/base-doble-vacio.json --nueva .artifacts/s2/evaluacion/nueva-doble-vacio.json --salida .artifacts/s2/evaluacion/comparacion-doble-vacio.json
```

El primer reporte de cada par usa los 18 IDs originales. La comparación presenta
15 casos con evidencia y 3 negativos en el grupo compartido; RAG-019 va separado,
con hit@5 N/A y distractores, sin convertir 19/19 en una mejora de recuperación.

### Ejecutar E5/PostgreSQL reales sin cambiar el workflow

Seguir la [guía vigente](../../../../docs/00-gestion/arranque-s1.md), instalar el
workspace bloqueado, descargar/verificar explícitamente E5 y configurar el admin
local de pruebas. El runner crea una DB temporal; la prueba crea un esquema
migrado propio y dos corpus aislados. No se truncan datos ni se vacía el corpus cargado.

```bash
export WILLAKUY_TEST_ADMIN_URL='postgresql+psycopg://USUARIO:CLAVE_LOCAL@127.0.0.1:PUERTO/postgres'
export RAG_MODEL_MANIFEST=/ruta/absoluta/al/modelo/willakuy-model.json
export RAG_TEST_MODEL_MANIFEST="$RAG_MODEL_MANIFEST"
uv run --no-sync python -m tecnologia.infra.test_python
```

La prueba `test_incremental_real.py` se descubre automáticamente con las marcas
`postgres` y `real_model`. Escribe un directorio nuevo
`.artifacts/s2/evaluacion/real-<id>/` por ejecución; evita confundir salidas viejas
con una ejecución fallida. Primero ejecuta las bases cargada/vacía de 18 casos,
después las nuevas de 19, mediante la CLI pública del evaluador y la fábrica real.
Genera cuatro JSON/Markdown, dos comparaciones, metadatos, ingesta y comandos
sanitizados. Exige códigos `[0, 0, 0, 0]`. La CI ya publica `.artifacts/` como
`evidencia-s1`; dentro del artefacto la evidencia S2 conserva su ruta propia.

La comparación actual aísla el cambio de dataset sobre el mismo código del
motor; no representa una comparación funcional antes/después de H2. Para ese
contraste conservar los reportes base y repetir con el commit integrado de Henry,
el mismo modelo/manifiesto/firma, corpus y fragmentación, registrando ambas revisiones.

La prueba real no se omite por falta de DB/modelo cuando se solicita. En el
entorno local de esta entrega faltan servicios/pesos. La CI real se completó
y está registrada abajo; EL2 conserva pendiente el contraste final con H2. No se alteran dependencias, lockfile, motor ni workflow.

El análisis, inventario sintético, requisito de autorización institucional y
trazabilidad están en
[`02-estabilizacion-documental.md`](../../../../docs/01-analisis-de-sistema/02-estabilizacion-documental.md).

### Evidencia real de esta entrega

[CI 40150574414](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40150574414)
aprobada sobre la rama `89764e49df8c19f27a3eaa84048d4835f698272f`
(checkout merge `81586b683d0755fe7c9d661d543d24f6697a442d`): 213 tests Python,
19 Flutter, OpenSpec, análisis/formato, build y aceptación real existentes.
No acredita todavía los escenarios nuevos de H2/I3.

Los cuatro reportes E5/PostgreSQL y las dos comparaciones están conservados en
[real-3b3783d4b691](../../../../.artifacts/s2/evaluacion/real-3b3783d4b691/).
Base: 15/15 hit@5 de documento/página/pasaje, 54/54 citas, 18/18 vacío.
Nueva: 15/15, 57/57 citas, 19/19 vacío, sin errores de contrato. En los 18 IDs
compartidos no cambian las métricas. RAG-019: 3 distractores citados; hit@5 N/A.
PostgreSQL 16.12, pgvector 0.8.1, E5 revisión fija, dimensión 384 normalizada.
Comandos, hashes, firma, manifiesto y fragmentación están en los JSON reales.
El [artefacto CI original](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40150574414/artifacts/12582254803)
fue descargado y comprobado contra su SHA-256 publicado; sus reportes no se editaron.
El contraste funcional con H2 permanece pendiente de su entrega, sin convertirlo
en una tarea completada por haber evaluado el motor previo.
