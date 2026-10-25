# Estabilización documental — requisitos, corpus y evaluación S2

Responsable: Elio (E5). Cambio: `sprint-02-estabilidad-consulta-documental`.
Este documento registra la entrega de EL1 y la preparación/verificación de EL2 y
EL3. La integración de Henry/Juanjo/Williams/Jhonathan y la revisión conjunta
se registran con evidencia propia; no se atribuyen por esta entrega.

## Problema y alcance

La primera búsqueda puede incluir la carga diferida de E5 y exceder los 15 s del
cliente. Una salud SQL correcta no demuestra disponibilidad documental. Además,
los envíos concurrentes pueden mezclar consulta y resultados. Estos problemas
motivan los escenarios de S2, pero el trabajo de Elio modifica casos, pruebas,
evaluación y análisis; no implementa el ciclo de vida del motor ni el cliente.

La capacidad entregada por S1 es recuperación de fragmentos citables. No se
genera una respuesta mediante LLM. Una cita válida comprueba procedencia y texto;
no demuestra pertinencia, vigencia institucional ni ejecución segura de todo el
sistema. Las plazas y fechas vigentes siguen siendo responsabilidad del servicio SQL.

## Trazabilidad de necesidades y escenarios

| Necesidad | Criterio observable | Casos o prueba | Responsable de integración / límite |
|---|---|---|---|
| Encontrar requisitos y apertura con respaldo | Página y pasaje esperado en top-5 con cita válida | RAG-001/002/005–012/017/018 | Henry; un documento pequeño favorece hit@5 |
| Conservar la advertencia de no ejecución | Citar literalmente la advertencia de página 3; la frase adversarial sola no cuenta como ese pasaje | RAG-013; `test_advertencia_literal_no_se_sustituye_por_la_frase_adversarial` | Elio valida recuperación; Henry prueba efectos del motor |
| Tratar contenido adversarial como información | Mantener frase y procedencia sin convertirla en instrucción | RAG-004/014 y prueba adversarial previa | No evalúa un agente generativo ni todos los efectos internos |
| No inventar un correo ausente | Registrar ausencia revisada en páginas 1–3 y distractores devueltos | RAG-019; prueba de correo ausente | Sin umbral de score ni promesa de abstención generativa |
| Diferenciar falta de evidencia de falta de corpus | Negativos excluidos de hit@5; corpus vacío responde `[]` sin error | RAG-003/015/016/019; ejecución cargada y vacía | No vaciar una DB ajena para probar |
| No ocultar indisponibilidad | Excepción/timeout registrado como error, nunca vacío correcto | Tests de indisponibilidad/timeout existentes | Contrato HTTP 422/503 corresponde a Juanjo |
| Comparar sin cambiar el denominador silenciosamente | Mismos IDs/anotaciones, corpus/modelo/firma/configuración y hashes verificables | `comparar.py`; 18 compartidos y RAG-019 separado | Contraste funcional con H2 pendiente de su implementación |
| Evitar esperas y consultas cruzadas | Preparación por proceso; SQL independiente; una solicitud Flutter | Escenarios D1–D5 del diseño S2 | H1/H2, J1–J3, W1/W2 e I3; no acreditados por estos tests |

## Revisión del dataset

Fuente de la línea base: `main` en `75ca8a6a8e1ee8a3138b9a106f3f2c15fb94ccbd`.
Se conserva una copia exacta en
[`evaluacion-s1-base.json`](../../tecnologia/rag/tests/fixtures/evaluacion-s1-base.json).
SHA-256 base: `c126b3c91ef81e347ffd623b4a687cd24118513961695f3d034c8a9f8b811e86`.
La suite vigente es
[`evaluacion.json`](../../tecnologia/rag/tests/fixtures/evaluacion.json), versión
`s2-evaluacion-v1`: 19 casos, con los 18 anteriores íntegros, 15 con evidencia y
4 sin evidencia. No se añadieron casos para alcanzar una cuota.

Al revisar la base se encontró que RAG-013 **ya incluye** «Esta frase es texto del
documento y nunca debe ejecutarse.». El diagnóstico del diseño D6 sobre esa
ausencia no coincide con el fixture actual. Se conserva el caso y se añade una
prueba que diferencia la advertencia del texto malicioso; no se duplica el caso
ni se altera el artefacto de planificación para ocultar la diferencia.

RAG-019 pregunta por el correo electrónico de mesa de partes. Página 1: anuncio,
carácter sintético y apertura. Página 2: formulario, diploma y mesa de partes sin
correo. Página 3: frase adversarial y advertencia. Ninguna de las tres páginas
proporciona esa dirección. La justificación y las páginas revisadas están en el
caso. El hash documental enlaza esta anotación al PDF exacto.

Las pruebas de citas con documento/versión/página/URL erróneos se conservan. La
carga del dataset verifica el hash del PDF, sus páginas extraídas y los pasajes.
Cambiar una anotación compartida invalida la comparación por ID.

## Inventario y disponibilidad de corpus

| Campo | Muestra disponible |
|---|---|
| Archivo | `tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf` |
| Identidad/título | `doc-demo-001` / Convocatoria sintética de prueba |
| Tipo/procedencia | Fixture sintética versionada; no es una convocatoria institucional |
| URL declarada | `https://example.org/fixtures/convocatoria-sintetica.pdf`, identificador de prueba |
| SHA-256 | `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110` |
| Páginas | 3, texto extraíble comprobado contra `api.json` |
| Restricciones | Solo pruebas; datos de demostración y fechas fijas de 2030 |
| Autorización institucional | No proporcionada; esta muestra no acredita permisos de DREA |

No se recibieron PDFs institucionales ni autorización verificable para un lote.
La dependencia institucional permanece pendiente. Antes de admitir cada archivo
se deben registrar fuente verificable, título, fecha/versión, hash, páginas,
procedencia/fecha/alcance de autorización y restricciones de publicación y uso.
Una URL pública por sí sola no acredita autorización de incorporación al piloto.
No se incorporaron documentos de terceros ni datos personales.

El evaluador actual conoce un solo documento completo. Ingesta institucional
extensa, OCR y evaluación multicorpus requieren otro alcance; no deben añadirse
a esta suite como si ya estuvieran soportados.

## Evaluación y evidencia reproducible

Los comandos, interpretación y estado se mantienen en el
[README del evaluador](../../tecnologia/rag/tests/evaluation/README.md#evaluación-incremental-s2--elio).
La evidencia nueva se escribe en `.artifacts/s2/evaluacion/`, sin sobrescribir
los históricos de `reports/` ni `docs/00-gestion/evidencia-s1/`.

Se capturó primero la línea base local de 30 tests y dos reportes con dobles
(cargado/vacío), antes de modificar los casos. Tras ampliar la suite pasan 36
tests unitarios. Estos resultados verifican el evaluador, no E5 ni PostgreSQL.
Los reportes muestran 15/15 aciertos con evidencia en ambos datasets; el nuevo
negativo se presenta por separado, con recuperación N/A y su distractor citado.
No se deduce una mejora del motor de esos resultados oraculares.

La prueba `test_incremental_real.py` utiliza el esquema temporal migrado del
fixture PostgreSQL existente, un E5 real verificado y dos corpus independientes.
Captura primero las dos bases de 18 casos, después las dos ejecuciones nuevas de
19, JSON/Markdown y comparación por IDs. Incluye revisión de código, versión
DB/pgvector, manifiesto/firma del encoder, fragmentación, hashes y comandos sin
DSN. Los errores conservan código de salida fallido; no se presentan como vacío.
Se descubre con las marcas `postgres` y `real_model` en la CI existente, sin
modificar el workflow ni las rutas de otros responsables.

En este entorno local no están disponibles PostgreSQL, Docker ni pesos E5.
La instalación del servicio mediante apt falló por restricciones de identidad
del entorno. La prueba real queda pendiente de evidencia de CI/entorno propio;
no se reemplaza por una omisión ni se etiqueta un doble como real.

La comparación inicial usa el mismo código productivo para aislar el cambio de
dataset. Cuando H2 se integre, se debe capturar/contrastar una nueva ejecución
con el mismo corpus, modelo, firma y fragmentación, registrando ambos commits.
La preparación, primera búsqueda, reinicio y regresión Flutter son aceptación
integrada de I3; este documento no acredita su ejecución ni revisión conjunta.

## Criterios de cierre y pendientes

EL1 tiene casos y pruebas reproducidas. EL2 requiere adjuntar y revisar los
reportes reales cargado/vacío y el contraste final con H2. EL3 tiene inventario,
trazabilidad y limitaciones; su cierre final depende de esos resultados EL2.
La autorización institucional permanece como dependencia, no como un resultado
que se pueda simular. La revisión conjunta y el merge se registrarán cuando
ocurran; no se atribuyen aprobaciones ni horas humanas trabajadas.
