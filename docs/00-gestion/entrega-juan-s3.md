# Avance S3 — Juan Josué

Fecha: 2026-11-04, America/Lima. Base: `45fbb74`.
Rama: `codex/s3-j1-contrato-respuestas`.
Cambio: `sprint-03-respuestas-documentales-citadas`, schema `spec-driven`.
Estado: **contrato J1 preparado y validado; conformidad de consumidores comunicada
por Juan**. J2/J3 no implementados en esta entrega.

## Artefactos J1

- [Contrato para consumidores](../api/respuesta-documental-interface.md): entrada,
  estados 200, errores 422/429/503/504, evidencia/citas, límites, CORS objetivo,
  frontera con Henry y reglas que requieren validación del servicio.
- [Borrador OpenAPI](../../tecnologia/backend/tests/fixtures/respuesta-documental/contrato.openapi.json):
  una ruta futura, un ejemplo de solicitud y ocho ejemplos de respuesta sintéticos.
- [Pruebas de contrato](../../tecnologia/backend/tests/test_respuesta_documental_contrato.py):
  validez OpenAPI, forma de ejemplos/errores, pasaje sintético completo y referencias,
  longitud tras normalización, rechazos de tipos/estados/citas/URLs y mensajes inseguros.

OpenAPI runtime mantiene seis rutas GET. No se cambian backend de producción,
motor RAG, Flutter, evaluación de Elio, runner, dependencias ni lockfiles.
Los ejemplos son fixtures de pruebas, no salidas de un modelo ejecutado.

## Verificación local

- `.venv/Scripts/python.exe -m pytest tecnologia/backend/tests/test_respuesta_documental_contrato.py -q`:
  **42 aprobadas**, sin omisiones; advertencia existente de Starlette/httpx visible.
- Ruff: análisis y formato correctos del test nuevo.
- OpenSpec 1.14.1 `validate --all --strict --no-interactive`: **6/6 aprobados**.
- JSON, enlaces locales y diff comprobados.

Las pruebas validan artefactos y ejemplos; no acreditan POST operativo, preflight
real, límite de tiempo funcional, DB/E5/LLM ni calidad generativa. Esos escenarios
corresponden a H2/H3, J2/J3, EL2 e I3 y requieren evidencia propia.

## Coordinación comunicada y siguiente integración

Juan comunicó en este chat «ya confirmaron sigue» tras presentar el contrato para
Henry/Williams/Jhonathan y su compatibilidad con el evaluador de Elio. Se registra
esa conformidad comunicada respecto de entrada, estados, errores, fuentes,
límites y CORS; no se atribuyen mensajes directos, revisiones formales ni firmas.
Henry debe concretar la interfaz pública de servicio/cierre en H1.

La evidencia I1 del PR #25 usa contexto 2048 y temperatura 0,1 frente a los valores
8192 y 0 del diseño: Henry/Jhonathan deben conciliar el perfil y demostrar viabilidad.
No se modifica ese perfil ni se convierte la diferencia en un bloqueo de las
pruebas aisladas de contrato.

Elio coordina el checklist compartido, que conserva 0/15 casillas aceptadas.
Esta entrega aporta contrato, ejemplos, verificación y coordinación comunicada
para que Elio contraste J1. No acredita integración en main ni cierre de S3.
Al revisar referencias remotas no se encontró implementación H1/H2 publicada;
J2 puede construirse con proveedores controlados solo en tests, y su integración
real exige la interfaz/módulo de Henry y un entorno LLM verificado. No se inventa
una fábrica Python ni se implementa el motor de Henry desde esta entrega.
