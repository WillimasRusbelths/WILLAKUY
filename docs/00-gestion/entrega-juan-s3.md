# Avance S3 — Juan Josué

Fecha: 2026-11-04, America/Lima. Base: `45fbb74`.
Rama J1: `codex/s3-j1-contrato-respuestas`; continuación J2: `codex/s3-j2-api-respuestas`.
Cambio: `sprint-03-respuestas-documentales-citadas`, schema `spec-driven`.
Estado: **contrato J1 preparado y validado; conformidad de consumidores comunicada
por Juan**. Construcción independiente J2 probada; conexión real H1/H2 y cierre J3 pendientes.

## Artefactos J1

- [Contrato para consumidores](../api/respuesta-documental-interface.md): entrada,
  estados 200, errores 422/429/503/504, evidencia/citas, límites, CORS objetivo,
  frontera con Henry y reglas que requieren validación del servicio.
- [Borrador OpenAPI](../../tecnologia/backend/tests/fixtures/respuesta-documental/contrato.openapi.json):
  una ruta futura, un ejemplo de solicitud y ocho ejemplos de respuesta sintéticos.
- [Pruebas de contrato](../../tecnologia/backend/tests/test_respuesta_documental_contrato.py):
  validez OpenAPI, forma de ejemplos/errores, pasaje sintético completo y referencias,
  longitud tras normalización, rechazos de tipos/estados/citas/URLs y mensajes inseguros.

La entrega J1 del [PR #27](https://github.com/WillimasRusbelths/WILLAKUY/pull/27)
mantiene seis rutas GET y no modifica producción. La continuación J2 de esta rama
añade el POST junto con sus schemas/contrato y pruebas, como se detalla abajo.
Los ejemplos son fixtures de pruebas, no salidas de un modelo ejecutado.

## Verificación local de J1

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

## Construcción independiente J2

Después de registrar la conformidad, Juan solicitó continuar. Se implementan en
el backend la ruta POST, entrada estricta/trim, formas de éxito y error, CORS,
mapa confiable de fuentes, cupo único y plazo HTTP total de 25 s. Se conservan
las seis rutas previas sin modificar sus contratos. OpenAPI versionado contiene
siete rutas y 27 ejemplos de respuesta verificables junto con sus tests.

Se recupera mediante el proveedor S2 preparado, se deduplica por identidad/
versión/página/hash y se entregan copias al adaptador. Se rechazan fuentes
modificadas, referencias inválidas y consulta distinta; los errores conservan
solo el mapa original verificado. Una recuperación tardía no inicia inferencia.
Tras cancelación/plazo, se observa el trabajo antes de liberar el cupo; el cierre
espera tareas y cierra servicio antes de liberar Engine, incluso ante fallos de cierre.

`create_app(..., respuesta_factory=...)` permite composición independiente con
la frontera interna del backend; no es una fábrica pública del paquete de Henry.
La interfaz/adaptador definitivo sigue pendiente de H1/H2. Sin configuración/
servicio se responde abstención vacía sin inferencia o 503 con fuentes confiables.
No se añade LLM ficticio, prompt alternativo, transporte, dependencia ni configuración
de URL/modelo aún no coordinada. No se cambian motor, Flutter ni runner de otros autores.

Verificación final local de esta rama:

- Suite backend `-m 'not postgres'`: **194 aprobadas, 28 deseleccionadas**,
  23,90 s; advertencia existente de Starlette/httpx. Selección parcial explícita.
- Incluye los 42 casos de J1 y 35 casos nuevos J2 de HTTP, errores, fuentes,
  concurrencia, plazo/resultado tardío, cancelación, cierre y CORS.
- Ruff, formato, OpenSpec estricto, JSON/OpenAPI y enlaces comprobados.
- Se amplió el ciclo PostgreSQL/E5 real existente con POST vacío, 503 con fuentes
  auténticas y continuidad SQL/herramienta, además de caída DB. No se ejecutó
  localmente: Docker Desktop no responde (`dockerDesktopLinuxEngine` ausente).

La CI de J1 aprobó en [41954733750](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/41954733750);
no acredita el código J2 posterior ni aceptación LLM. J2 se publica para revisión
como construcción independiente; no cerrar J2/J3 por usar dobles ni fusionar
esta séptima ruta como entrega completa sin el contraste real previsto.

Pendientes concretos: H1/H2 para conectar servicio/prompts/presupuestos internos,
H3 e I1 para regresión generativa real J3, y luego EL2/I3 para aceptación del equipo.
Los resultados de construcción independiente pueden contrastarse sin esperar I3.
