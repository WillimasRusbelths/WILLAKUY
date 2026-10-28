# Evaluación de recuperación y citas — S1 y S2

Responsable original: Elio. Rama histórica cerrada: `test/s1-evaluacion-rag`.
La revisión técnica delegada y los resultados integrados están en el
[cierre de S1](../../../../docs/00-gestion/cierre-s1.md).
Esta carpeta es infraestructura de pruebas; producción no debe importarla.

## Alcance y resultados disponibles

S1 entregó casos, evaluador independiente, CLI y reportes con 18 casos.
S2 conserva íntegros esos 18 IDs y anotaciones; añade únicamente `RAG-019`, correo
de mesa de partes ausente tras revisar las tres páginas. La suite actual tiene
**19 casos**: 12 recuperables, 4 sin evidencia y 3 de texto adversarial.
`RAG-013` ya contenía la advertencia de no ejecución en `main`; se conserva y se
añade una regresión que distingue esa advertencia de la frase adversarial sola.
El PDF compartido es `../fixtures/convocatoria-sintetica.pdf`,
no el antiguo DEDS adjunto: tres páginas, datos sintéticos, sin validación institucional.

La carga comprueba SHA-256, texto extraído de las tres páginas y cada pasaje esperado
usando `pypdf`. Una evidencia inexistente, hash alterado, caso duplicado o suite vacía
impide evaluar. Se conservan las claves previas de `evaluacion.json`; se añaden
versiones, evidencia literal y justificación para preguntas sin respuesta.

Los reportes históricos de `reports/` son **DOBLES DE PRUEBA** de 18 casos y se conservan como ejemplos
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
python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:referencia --modo doble --salida .artifacts/s2/evaluacion/doble-referencia.json
python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:vacio --modo doble --corpus-estado vacio --salida .artifacts/s2/evaluacion/doble-vacio.json
python -m tecnologia.rag.tests.evaluation --proveedor tecnologia.rag.tests.evaluation.doubles:fallos --modo doble --salida .artifacts/s2/evaluacion/doble-fallos.json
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

## S2: línea base y comparación incremental de Elio

Ejecución del 2026-10-28 sobre fuentes de `main` en
`612dddb35487fdb899c47f39bbef81e33e32121d`, con H1/H2 ya integrados.
La línea base se capturó antes de modificar casos/evaluador en este clon.
Se ejecutó nuevamente sobre las mismas dos DB propias: una con el único PDF
sintético y otra migrada sin documentos. No se cambió el motor, corpus ni modelo.
Esta comparación mide la ampliación del dataset; no reconstruye retrospectivamente
el motor anterior a H1/H2 ni demuestra una mejora causada por la estabilización.

Evidencia nueva, separada de S1:

- [Base real cargada](../../../../.artifacts/s2/evaluacion/base-real-cargado.md)
  y [vacía](../../../../.artifacts/s2/evaluacion/base-real-vacio.md): 18 casos.
- [Nueva real cargada](../../../../.artifacts/s2/evaluacion/nueva-real-cargado.md)
  y [vacía](../../../../.artifacts/s2/evaluacion/nueva-real-vacio.md): 19 casos.
- [Comparación cargada](../../../../.artifacts/s2/evaluacion/comparacion-real-cargado.md)
  y [vacía](../../../../.artifacts/s2/evaluacion/comparacion-real-vacio.md), con JSON
  de igual nombre y métricas por IDs compartidos, añadidos y retirados.
- [Registro de ejecución](../../../../.artifacts/s2/evaluacion/README.md): comandos,
  hashes, inventario y particularidades del entorno aislado utilizado.
- [Análisis y requisitos EL3](../../../../docs/01-analisis-de-sistema/02-estabilizacion-documental.md).

| Grupo real | Evidencia hit@5 | Citas válidas | Vacío correcto |
|---|---|---|---|
| Base, 18 IDs | 15/15 | 54/54 | 18/18 en DB vacía |
| Nueva, mismos 18 IDs | 15/15 | 54/54 | 18/18 en DB vacía |
| Añadido RAG-019 | N/A (0 casos con evidencia) | 3/3 | 1/1 en DB vacía |
| Nueva completa, 19 IDs | 15/15 | 57/57 | 19/19 en DB vacía |

Los cuatro negativos de la nueva ejecución cargada devolvieron 12 distractores
en total. El correo sigue ausente: una cita válida de esos distractores no lo
responde. `umbral_abstencion` permanece `null`.

Para repetir EL2 en un entorno estándar, seguir la guía de arranque y crear dos
bases temporales propias con `tecnologia.infra.testing.temporary_databases`.
Migrar ambas mediante `python -m alembic -c tecnologia/backend/alembic.ini upgrade head`
con su `DATABASE_URL`; ingerir el PDF solo en la cargada. Descargar/verificar E5
explícitamente con `willakuy-rag descargar-modelo` antes de evaluar. Mantener ambas
DB durante base/nueva; no borrar ni reingerir entre ejecuciones.
Los metadatos deben registrar commit, cambios locales, hashes de fuentes, versión
DB/pgvector, revisión E5, dimensión, normalización y firma/manifiesto verificados.
En el entorno utilizado se registró la base remota y hashes del árbol modificado;
no se atribuye a esos cambios un commit remoto todavía inexistente al medir.

Antes de cambiar archivos, guardar el dataset y ejecutar la CLI existente con
`--modo real`, los metadatos reales y rutas nuevas `base-real-cargado.json` y
`base-real-vacio.json`. Tras el cambio, repetir los comandos variando solo
`--salida` a `nueva-real-cargado.json` / `nueva-real-vacio.json` y el archivo de
metadatos de la nueva ejecución. Verificar que las fuentes del motor y los hashes
de modelo/PDF permanecen iguales. Los comandos exactos ejecutados están en
`base-comandos-reales.json` y `nueva-comandos-reales.json` de la evidencia.

Comparar ambos pares con la extensión aditiva de `core.py`:

```bash
uv run --no-sync python - <<'PY'
import json
from pathlib import Path
from tecnologia.rag.tests.evaluation.core import comparar_reportes, markdown_comparacion

root = Path('.artifacts/s2/evaluacion')
for estado in ('cargado', 'vacio'):
    base = json.loads((root / f'base-real-{estado}.json').read_text())
    nueva = json.loads((root / f'nueva-real-{estado}.json').read_text())
    comparacion = comparar_reportes(base, nueva)
    destino = root / f'comparacion-real-{estado}.json'
    destino.write_text(json.dumps(comparacion, ensure_ascii=False, indent=2) + '\n')
    destino.with_suffix('.md').write_text(markdown_comparacion(comparacion))
PY
```

El comparador recalcula denominadores a partir de los casos, comprueba igualdad de
modelo/corpus/estado y definición de cada ID compartido, y rechaza mezcla de modo
real/doble. No usa la diferencia de 54 a 57 citas como mejora. Los reportes
individuales conservan `schema_version=1.0`; se añaden justificación de ausencia
y páginas revisadas a cada caso sin eliminar campos. Las anotaciones negativas
deben declarar la revisión de todas las páginas. El título S1 del renderizador
histórico no modifica el dataset S2 ni el modo registrado en sus metadatos.
