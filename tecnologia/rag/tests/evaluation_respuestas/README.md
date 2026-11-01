# Evaluador de respuestas S3

Responsable: Elio Huaman Aquino. Implementación asistida por Codex.
CLI separada del evaluador histórico de recuperación. Implementa D2/D6 del
[diseño S3](../../../../openspec/changes/sprint-03-respuestas-documentales-citadas/design.md).
J1 todavía no está publicado en la base inspeccionada; habrá que contrastar su
contrato antes de integrar. No modifica API, generador, E5, ingesta ni los 19 casos.

## Estado comprobado

Dataset de 11 casos y rúbrica previa en
[fixtures/respuestas](../fixtures/respuestas/rubrica.md).
Se verifica SHA-256 del PDF, extracción de las tres páginas con pypdf ya fijado
por el proyecto y pasajes/IDs contra las anotaciones existentes.
26 pruebas unitarias aprobadas; Ruff/formato aprobados. Son pruebas del evaluador.
La ejecución real de EL2 sigue bloqueada por J1, H1/H2/H3 e I1 ausentes en main.

## Reproducción de pruebas aisladas

Desde la raíz, con el entorno del proyecto instalado según su lockfile:

```bash
python -m unittest tecnologia.rag.tests.evaluation_respuestas.test_evaluation_respuestas -v
ruff check tecnologia/rag/tests/evaluation_respuestas
ruff format --check tecnologia/rag/tests/evaluation_respuestas
python -m tecnologia.rag.tests.evaluation_respuestas.dobles --salida /tmp/s3-dobles-nuevo
python -m tecnologia.rag.tests.evaluation_respuestas \
  --ejecucion /tmp/s3-dobles-nuevo/ejecucion.json \
  --revisiones /tmp/s3-dobles-nuevo/revisiones.json \
  --salida /tmp/s3-reporte-nuevo
```

El último comando debe devolver **1**: se sembraron cita falsa, falta de respaldo
y abstención indebida. Conserva reportes, no sobrescribe un directorio existente.
El generador de dobles está exclusivamente bajo tests. Los unittest también
se descubren en pytest normal, sin requerir pesos LLM.

## Entrada de una ejecución real futura

La CLI analiza una captura, no llama al modelo. Así permite conservar intentos
fallidos y aplicar revisión posterior a la misma salida sin repetir inferencia.
La instrumentación se conectará a la interfaz definitiva de H2/J1 cuando exista;
no se inventa ahora otro contrato runtime para Henry. El equipo puede exportar
esta estructura desde su runner real sin alterar el producto.

El JSON de ejecución contiene:

- `modo`: `real_declarado` o `doble_solo_tests`. Cambiar la etiqueta no prueba un entorno.
- `dataset_sha256`: hash canónico JSON calculado por `core.digest(dataset)`.
- `metadatos`: `commit` completo, `arbol_limpio` booleano, `perfil_sha256`,
  `prompt_sha256`, `e5_sha256` (manifiesto verificado), `corpus_sha256` (PDF),
  `servidor` con versión, `modelo_digest` completo, `parametros`, `versiones`,
  `evidencia_entorno` y `preparacion_ms`.
- `casos`: una entrada por cada ID del dataset, sin omisiones ni duplicados.
  Cada entrada incluye `id`, `http_status`, `salida` completa, `contexto` completo
  con los IDs F1–F5 **efectivamente enviados al generador**, `llamadas_llm` y
  `latencia_ms`. No reconstruir contexto con un GET posterior: podría ser distinto.

Ejecutar los casos `cargado` con PDF ingerido en una DB propia y el caso `vacio`
contra otra DB propia migrada sin documentos. Preparar/verificar E5 y el LLM
fuera de la medición. Conservar errores como errores. Registrar comandos, versiones,
configuración sin secretos, hashes/PID y evidencia de cada DB y proveedor en
`evidencia_entorno`; no publicar DSN, claves, rutas privadas ni pesos.
El contexto de captura usa las mismas siete claves que las fuentes D2, sin
`puntuacion`. El contexto puede contener distractores; las fuentes finales solo
contienen las citadas. La salida es el cuerpo D2 original, sin normalización posterior.

Ejemplo de **forma de revisión**, sin juicio prefijado para una ejecución real:

```json
{
  "RESP-001": {
    "registro_sha256": "hash canónico del registro capturado",
    "revisor": "identidad real de quien revisó",
    "procedencia": "humano",
    "fecha": "fecha efectiva de revisión",
    "criterio": "rúbrica versionada y criterio aplicado",
    "decision_correcta": true,
    "motivo_decision": "explicación tras leer pregunta, salida y pasajes",
    "afirmaciones": [
      {"indice": 0, "respaldada": true, "motivo": "justificación específica",
       "pasajes": [{"cita_id": "F1", "texto": "extracto literal revisado"}]}
    ],
    "hechos": [
      {"id": "H1", "indices": [0], "motivo": "cómo se cubre el hecho"},
      {"id": "H2", "indices": [0], "motivo": "cómo se cubre el segundo hecho"}
    ]
  }
}
```

Índices de afirmación desde cero. Completar todos los casos: negativos/vacío
tienen listas de revisión vacías y decisión/motivo revisados. Una salida con dos
afirmaciones exige dos juicios independientes. Si Codex realiza la revisión,
usar `procedencia: "Codex"` e identificarlo en `revisor`, sin atribuir revisión humana.

## Salidas y códigos

`reporte.json` conserva cada registro completo, revisión, incidencias, hashes,
metadatos y numeradores/denominadores. `reporte.md` resume resultados y enlaza
conceptualmente al JSON de igual directorio. Los hashes de archivos y los del JSON
canónico son identidades distintas; ambos se registran en la evidencia.

| Código | Significado |
|---|---|
| 0 | Suite sin incidencias, procedencia declarada completa; candidata a contraste real |
| 1 | Incidencias en uno o más casos, incluidos fallos técnicos/revisión faltante |
| 2 | Entradas inválidas o error de archivos; evaluación no completada |
| 3 | Suite aislada aprobada o procedencia incompleta; no candidata real |

`aceptacion_real` permanece false: un archivo no acredita por sí solo que hubo
DB/E5/LLM reales. `candidata_revision_real` exige suite sin incidencias y metadatos
declarados completos; se contrasta externamente antes de aceptar. No es una firma.
La herramienta registra el juicio semántico; no sustituye al revisor ni demuestra
entailment automáticamente. No copiar las revisiones sembradas a una ejecución real.

[Evidencia y bloqueos](../../../../.artifacts/s3/evaluacion/README.md) ·
[Análisis y trazabilidad](../../../../docs/01-analisis-de-sistema/03-respuestas-documentales.md).
