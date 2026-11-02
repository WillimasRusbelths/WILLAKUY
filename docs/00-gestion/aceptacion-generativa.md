# Guía de aceptación generativa (E4)

Runner separado de la CI del Sprint 2: `python -m tecnologia.infra.acceptance_generacion`.
Un requisito ausente falla o bloquea; nada se omite en silencio y ningún modo de estas
comprobaciones parciales cierra el Sprint 3.

## Modos

| Modo | Qué hace | ¿Cierra S3? |
|---|---|---|
| `preflight` | Verifica URL local del LLM, Ollama y modelo preparado, variables, build de Flutter y que exista `POST /responder` | No |
| `controlado` | Levanta un proveedor falso (doble) y comprueba fallos del POST: formato inválido, entrada inválida, proveedor caído, operación ocupada y plazo agotado | No |
| `real` | Regresión S2 completa y escenarios con Ollama real | Sí, cuando exista y todo esté aprobado |

Estados por comprobación: `aprobado`, `fallido` o `bloqueado`. El código de salida es 0 solo si
no hay fallidos ni bloqueados. La evidencia queda en `.artifacts/s3/aceptacion/` (ignorada por git).

## Preflight

    python -m tecnologia.infra.acceptance_generacion --modo preflight

Requiere `WILLAKUY_TEST_ADMIN_URL`, `RAG_MODEL_MANIFEST` y el build de Flutter web.
Para preparar el modelo local, ver `docs/00-gestion/ejecucion-s3.md` y `tecnologia/infra/llm/`.

## Controlado

1. Preparar la API con el entorno de aceptación S2 (base temporal `_test`, migraciones, E5 y corpus
   cargados), igual que `tecnologia/infra/acceptance.py`.
2. Iniciarla con `WILLAKUY_LLM_ENABLED=true`, `WILLAKUY_LLM_BASE_URL=http://127.0.0.1:11435` y
   `WILLAKUY_LLM_MODEL` con el modelo del perfil.
3. Ejecutar:

       python -m tecnologia.infra.acceptance_generacion --modo controlado --api-url http://127.0.0.1:8000

El runner abre el proveedor falso en el puerto 11435 (`--proveedor-puerto`) y lo detiene al terminar.
Con la ruta ausente o la API apagada, todos los escenarios quedan `bloqueado`.

## Limitaciones conocidas

- Los escenarios `respondida_con_citas_200` y `recuperacion_del_proveedor` quedan bloqueados hasta
  que H2 fije el contrato de propuesta y el prompt.
- Los códigos y formas de error son los propuestos en el diseño (D2); se ajustan a la
  implementación real de J2 cuando exista.
- Todo lo que usa el proveedor falso es un doble y no acredita generación real.