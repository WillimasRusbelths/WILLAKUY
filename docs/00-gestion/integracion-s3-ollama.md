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
   `WILLAKUY_LLM_MODEL=qwen2.5:1.5b-instruct-q4_K_M`.
3. Ejecutar el [preflight](aceptacion-generativa.md). Registrar por separado la
   preparación de Ollama y E5, el tiempo de la API y el del cliente. El modo
   controlado requiere un proceso de API de pruebas y un puerto aislado para
   el doble, según su guía.

## Evidencia pendiente para cerrar

- Con el corpus sintético, comprobar en Flutter una respuesta con citas, una
  abstención con distractores y la continuidad de la consulta de plazas y la
  búsqueda documental. En un entorno aislado, interrumpir el proceso de Ollama
  de pruebas, verificar que Flutter muestre el error y las fuentes recuperadas,
  y comprobar el reintento tras restaurarlo (I3).
- Ejecutar el [evaluador](entrega-elio-s3.md) con la salida real y registrar
  los fragmentos suministrados al generador y la revisión por afirmación (EL2).
- Con los resultados, contrastar el checklist, documentar la arquitectura y
  conservar evidencia del cierre (J3 y EL3). El PR de integración y la CI base
  aportan evidencia de regresión.
