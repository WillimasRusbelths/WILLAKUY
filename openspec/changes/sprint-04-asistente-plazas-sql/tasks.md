## 1. Henry — interpretación y orquestación

- [x] 1.1 (H1) Definir e implementar el intérprete puro de catálogo, listado y detalle. Responsable Henry. Rutas `tecnologia/backend/src/willakuy_backend/asistente_plazas/interpretacion.py` y `tecnologia/backend/tests/test_asistente_plazas_interpretacion.py`. Dependencia herramienta SQL v1 en main. Estimación 2 h. Aceptación reconoce los patrones acordados y conserva UGEL/ID literales; rechaza preguntas fuera del alcance. Evidencia casos positivos, negativos y límites.
- [x] 1.2 (H2) Componer el intérprete y la herramienta en un servicio. Responsable Henry. Rutas `tecnologia/backend/src/willakuy_backend/asistente_plazas/servicio.py` y `tecnologia/backend/tests/test_asistente_plazas_servicio.py`. Dependencia H1; puede comenzar con contratos y dobles de prueba. Estimación 2 h. Aceptación una invocación por pregunta admitida y ninguna por pregunta no soportada; se conservan datos, origen y fallos. Evidencia pruebas de orquestación.

## 2. Juanjo — contrato e integración HTTP

- [x] 2.1 (J1) Versionar el contrato del POST y sus ejemplos. Responsable Juanjo. Rutas `docs/api/openapi.yaml` y `docs/api/asistente-plazas-interface.md`. Dependencia ninguna tarea de implementación; coordina con Henry, Williams y Elio. Estimación 1,5 h. Aceptación schemas coherentes para resultados, no soportada y errores con ejemplos sintéticos. Evidencia validación OpenAPI y ejemplos.
- [x] 2.2 (J2) Integrar la ruta y su configuración con el pool del backend. Responsable Juanjo. Rutas `tecnologia/backend/src/willakuy_backend/api.py`, `tecnologia/backend/src/willakuy_backend/asistente_plazas_http.py` y `tecnologia/backend/tests/test_asistente_plazas_http.py`. Dependencia J1; puede construir con servicio doble, la integración exige H2. Estimación 2,5 h. Aceptación mapea estados, respeta habilitación y privacidad y conserva rutas existentes. Evidencia pruebas HTTP y regresión con DB real.

## 3. Williams — experiencia Flutter

- [x] 3.1 (W1) Crear la vista y los estados del asistente de plazas. Responsable Williams. Rutas `tecnologia/app/lib/presentation/asistente_plazas_page.dart`, `tecnologia/app/lib/domain/` y `tecnologia/app/test/`. Dependencia contrato de diseño inicial para empezar con dobles. Estimación 2 h. Aceptación muestra ejemplos, datos y fuente, vacío y fuera de alcance. Evidencia pruebas de widgets.
- [x] 3.2 (W2) Conectar HTTP, navegación y reintento. Responsable Williams. Rutas `tecnologia/app/lib/data/`, `tecnologia/app/lib/main.dart`, `tecnologia/app/test/` y `tecnologia/app/README.md`. Dependencia W1/J1; recorrido real con J2. Estimación 2 h. Aceptación guarda el borrador ante fallo recuperable, evita duplicados y conserva las vistas actuales. Evidencia analyze, test y build.

## 4. Jhonathan — entorno y recorrido real

- [x] 4.1 (I1) Preparar aceptación reproducible con datos sintéticos y PostgreSQL aislado. Responsable Jhonathan. Rutas `tecnologia/infra/acceptance_asistente_plazas.py`, `tecnologia/infra/tests/` y `docs/00-gestion/ejecucion-s4.md`. Dependencia J1 para fijar el contrato; puede preparar entorno desde main. Estimación 2 h. Aceptación reutiliza fixtures, habilita el asistente solo en pruebas y documenta arranque, apagado y salida de evidencias. Evidencia comandos y comprobación de DB temporal.
- [x] 4.2 (I2) Ejecutar el recorrido Flutter, API y SQL con fallo recuperable. Responsable Jhonathan. Rutas runner de I1, `docs/00-gestion/ejecucion-s4.md` y resultados locales de aceptación. Dependencia I1, J2, W2 y EL1. Estimación 2 h. Aceptación comprueba resultado con fuente, vacío, fuera de alcance, fallo y reintento con SQL real; registra regresión de recorridos previos aplicables. Evidencia reporte y capturas con commit y versiones.

## 5. Elio — casos, evaluación y seguimiento

- [x] 5.1 (EL1) Anotar casos y resultados esperados con trazabilidad a los datos de plazas. Responsable Elio. Rutas `tecnologia/backend/tests/fixtures/asistente_plazas/` y `docs/01-analisis-de-sistema/04-asistente-plazas.md`. Dependencia ninguna para preparar fixtures; contrasta J1 antes de fijarlos. Estimación 2 h. Aceptación cubre catálogo, vigente, vacío, detalle, privacidad, no soportada y fallos. Evidencia datos sintéticos, resultados esperados y fuente.
- [ ] 5.2 (EL2) Contrastar resultados y coordinar revisión conjunta. Responsable Elio. Rutas `docs/01-analisis-de-sistema/04-asistente-plazas.md` y este checklist. Dependencia EL1/I2 y pruebas por autor; matriz inicial posible en paralelo. Estimación 2 h. Aceptación resultados trazados a casos, incidencias y PR, estado actualizado con evidencia y revisión conjunta registrada. Evidencia matriz y acta de cierre.

Las nueve entregas verificadas tienen trazabilidad en la [evaluación del Sprint 4](../../../docs/01-analisis-de-sistema/04-asistente-plazas.md).
EL2 queda abierto hasta registrar la revisión conjunta y la decisión del equipo sobre el candidato del [PR #39](https://github.com/WillimasRusbelths/WILLAKUY/pull/39).

## Pendiente que conserva Sprint 3

El [PR #31](https://github.com/WillimasRusbelths/WILLAKUY/pull/31) conserva su
aceptación de Ollama y Flutter. Jhonathan coordina el recorrido I3, Williams
apoya con Flutter, Henry con generación y Elio con el contraste de la evidencia.
Se mantiene el criterio de completar abstención y reintento después de reiniciar
Ollama, dentro del plazo aprobado. Si coinciden ambos sprints en la misma semana,
se registra la disponibilidad real y se reajusta el reparto antes de asumir
trabajo adicional.
