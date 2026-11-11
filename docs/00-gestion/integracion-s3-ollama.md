# Integración del Sprint 3 con Ollama

Candidato para revisión y aceptación. Reúne el entorno y las pruebas controladas
de los PR #25 y #26, el POST del #28, Flutter del #29 y el núcleo de validación,
citas y abstención del #30. La composición de la API usa el endpoint nativo de
Ollama y el perfil local D1.

## Preparar el entorno

1. Preparar Ollama y el modelo con el script de [I1](ejecucion-s3.md).
   Contrastar la versión y el digest completo con el
   [perfil](../../tecnologia/rag/src/willakuy_rag/llm/perfil.json).
   El límite del contexto y la temperatura son los de D1. Las mediciones
   preliminares de I1 usaron parámetros diferentes.
2. Seguir la [guía de arranque](arranque-s1.md) para PostgreSQL, E5 y Flutter.
   Ejecutar la API y Ollama en el mismo host, con Ollama escuchando en loopback.
   En la API configurar `WILLAKUY_LLM_ENABLED=true`,
   `WILLAKUY_LLM_BASE_URL=http://127.0.0.1:11434` y
   `WILLAKUY_LLM_MODEL=qwen3:4b-instruct-2507-q4_K_M`.
3. Ejecutar el [preflight](aceptacion-generativa.md). Registrar por separado la
   preparación de Ollama y E5, el tiempo de la API y el del cliente. El modo
   controlado requiere un proceso de API de pruebas y un puerto aislado para
   el doble, según su guía.

## Selección de evidencia con Ollama

Ollama selecciona hasta tres oraciones numeradas, o una lista vacía si el
documento no contiene el dato pedido. La API convierte esas selecciones en
afirmaciones literales y resuelve sus citas contra las fuentes recuperadas.
La salida del proveedor tiene un tope de 64 tokens. El contrato de Flutter,
el presupuesto de contexto y el plazo de generación de 20 s siguen vigentes.

## Evaluación del candidato

Con el entorno de aceptación instalado, configurar `WILLAKUY_TEST_ADMIN_URL` y
`RAG_MODEL_MANIFEST` según la [guía de arranque](arranque-s1.md), y dejar
Ollama escuchando en loopback con el perfil anterior. Ejecutar desde la raíz:

```bash
uv run --no-sync python -m tecnologia.rag.tests.evaluation_respuestas.capturar_ollama \
  --llm-url http://127.0.0.1:11434 --salida .artifacts/s3/aceptacion/ejecucion.json
```

La captura usa dos bases de prueba temporales en la instancia configurada.
El [evaluador](../../tecnologia/rag/tests/evaluation_respuestas/README.md)
consume la captura y una revisión vinculada a los registros de esa ejecución.
La [evidencia candidata](evidencia-s3-ollama/README.md) incluye 11 casos con
inferencia real y revisión por afirmación.

La CI del PR de integración ejecuta también el recorrido con Flutter real.
Para repetirlo en un host de pruebas, preparar Ollama y el modelo sin dejar
otro servidor escuchando en el puerto 11435, compilar Flutter web con la URL
de API `http://127.0.0.1:8000` e instalar Chromium de Playwright. El runner
inicia y detiene su propia instancia de Ollama, API y servidor web. Antes de
iniciar o reanudar el recorrido, carga el modelo y prepara el prefijo con una
consulta sintética independiente. Su tiempo queda registrado como preparación:

```bash
uv run --no-sync python -m tecnologia.infra.acceptance_ollama \
  --ollama /ruta/a/bin/ollama --salida .artifacts/s3/real
```

Conservar `el2.json`, `i3.json` y las capturas del navegador para la revisión.

## Evidencia pendiente para cerrar

- Con el corpus sintético, comprobar en Flutter una respuesta con citas, una
  abstención con distractores y la continuidad de la consulta de plazas y la
  búsqueda documental. En un entorno aislado, interrumpir el proceso de Ollama
  de pruebas, verificar que Flutter muestre el error y las fuentes recuperadas,
  y comprobar el reintento tras restaurarlo (I3).
- Repetir la captura y el contraste EL2 desde un checkout limpio del commit
  definitivo, con los resultados y la revisión vinculados a esa ejecución.
- Con los resultados, contrastar el checklist, documentar la arquitectura y
  conservar evidencia del cierre (J3 y EL3). El PR de integración y la CI base
  aportan evidencia de regresión.
