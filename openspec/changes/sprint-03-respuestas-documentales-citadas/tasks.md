# Tasks

**Planificación autorizada; implementación pendiente: 0/15 tareas.** IDs J/H/W/I/EL
son alias locales, no tickets externos. Cada persona tiene 4 h de entrega con
pruebas/documentación + 1 h de coordinación/revisión + 1 h de reserva = 6 h.
No son horas trabajadas ni disponibilidad individual confirmada. La capacidad y
el orden están en [sprint-03.md](../../../docs/00-gestion/sprint-03.md).

Rutas desde la raíz; las nuevas son previstas, no archivos ya implementados.
D1–D7 remiten al diseño. El contrato propuesto permite construir con dobles en
pruebas; cada ejecución real exige proveedores y entorno propios comprobados.
Elio coordina este checklist contrastando evidencia de los PR; los autores no
lo editan simultáneamente. Nadie sustituye sus pruebas por la revisión final.

## 1. Juanjo — contrato y backend

- [ ] 1.1 (J1, P0) Fijar el contrato aditivo D2 con consumidores y ejemplos verificables. Responsable: Juanjo (E3). Rutas: `docs/api/respuesta-documental-interface.md` (nuevo), ejemplos/tests bajo `tecnologia/backend/tests/`; borrador OpenAPI en su rama. Dependencia: plan integrado; independiente de implementar Henry/Flutter. Estimación: 0,75 h. Aceptación: entrada, dos estados 200, errores 422/429/503/504, fuentes, límites y CORS acordados; ejemplos positivos y fallos validados. No publicar séptima ruta runtime sin J2/J3. Evidencia: contrato, ejemplos y decisiones en PR, sin atribuir conformidades no ocurridas.
- [ ] 1.2 (J2, P0) Integrar el POST con el servicio de Henry y el ciclo S2 existente. Responsable: Juanjo (E3). Rutas: `backend/src/willakuy_backend/{api,rag,schemas,config}.py` bajo `tecnologia/`, `docs/api/openapi.yaml`, nuevos tests de respuesta backend y README backend. Dependencia: J1; construcción con proveedor controlado independiente de H2; integración real requiere H2 e I1. Estimación: 2,00 h. Aceptación: siete rutas coherentes, validación previa, errores seguros con fuentes confiables, cupo único, plazo total 25 s, CORS POST y cierre de recursos; SQL/GET documental operativos con LLM fallido. Evidencia: tests HTTP/contrato/cierre y resultados, sin respuestas simuladas en producto.
- [ ] 1.3 (J3, P0) Completar regresión integrada de contratos/SQL y arquitectura de lo entregado. Responsable: Juanjo (E3). Rutas: tests backend de contrato/PostgreSQL, README backend, `docs/02-arquitectura-software/arquitectura-integrada.md`, SVG/drawio existentes si la nueva frontera lo exige; manifiestos y `uv.lock` bajo su coordinación. Dependencia: J1/J2; módulos reales H2/H3 y DB propia para regresión; no espera I3 para probar su código. Estimación: 1,25 h. Aceptación: ejemplos/formas y rutas coinciden, plazas/herramienta SQL conservadas, LLM deshabilitado no rompe arranque; `httpx==0.28.1` declarado runtime si se usa y lock consistente, sin actualización oportunista. Documentación y parejas C4 reflejan implementación real. Evidencia: suites, diffs de manifests y enlaces/render revisados.

## 2. Henry — perfil, generación y validación

- [ ] 2.1 (H1, P0) Fijar el perfil local y contrato interno del generador propuesto en D1/D3. Responsable: Henry (E2). Rutas: `tecnologia/rag/src/willakuy_rag/llm/perfil.json` (nuevo), contrato de interfaz coordinado con Juan y README RAG. Dependencia: plan integrado; coordinación paralela con J1 e inventario I1, sin esperar implementaciones. Estimación: 0,75 h. Aceptación: modelo candidato, licencia y digests completos, versión del servidor, esquema JSON, parámetros/contexto y procedencia verificados; distinguir fijación documental de medición real posterior. No usar tag mutable como única identidad ni contratar nube. Evidencia: perfil reproducible y fuentes; cualquier incompatibilidad comunicada antes de integrar H2/I1.
- [ ] 2.2 (H2, P0) Implementar transporte local y servicio de respuesta sobre el retriever preparado. Responsable: Henry (E2). Rutas: `tecnologia/rag/src/willakuy_rag/{llm,respuestas,prompts}/`, pruebas propias en `tecnologia/rag/tests/` y README RAG. Dependencia: H1 y contrato J1; dobles permiten construir sin I1/J2; pruebas reales requieren I1. Estimación: 2,00 h. Aceptación: una llamada HTTP como máximo, corpus vacío sin inferencia, contexto acotado con fragmentos completos, propuesta estricta, IDs resueltos por servidor, rechazo de salida truncada/citas falsas y errores diferenciados con evidencia confiable; sin tocar ingesta/E5/evaluador de recuperación. Evidencia: pruebas positivas, abstención, formato, presupuesto y adversariales con dobles identificados.
- [ ] 2.3 (H3, P0) Verificar límites y fallos del servicio y ejecutar smoke real del perfil. Responsable: Henry (E2). Rutas: pruebas de llm/respuestas, README RAG, resultados `.artifacts/s3/henry/`. Dependencia: H1/H2; I1 para el smoke real y DB/E5 propios verificados; no espera I3/EL2 para probar su componente. Estimación: 1,25 h. Aceptación: HTTP LLM total 20 s/conexión 2 s, límite 64 KiB, ningún retry/descarga, fallo seguro y recursos cerrados; smoke con generador real, perfil/hashes y tokens/tiempos registrados. Dobles comprueban fallos difíciles de inducir; no acreditan fidelidad semántica, que EL2 evalúa. Evidencia: comandos/resultados y documentación del ciclo; si el perfil no cabe, bloqueo concreto y corrección antes de aceptación.

## 3. Williams — cliente y experiencia documental

- [ ] 3.1 (W1, P0) Añadir modelos y repositorio POST tipados según D2. Responsable: Williams (E1). Rutas: `tecnologia/app/lib/domain/`, `lib/data/http_consulta_repository.dart`, pruebas HTTP y fakes propios. Dependencia: contrato del plan; coordinar y congelar con J1 antes de integrar. No requiere API/LLM operativos. Estimación: 0,75 h. Aceptación: valida consulta/estado/afirmaciones/IDs/URLs y errores con fuentes; POST hasta 30 s sin cambiar 15 s de GET; fakes actualizados solo en tests. Evidencia: transporte simulado, cuerpos inválidos y presupuesto de ambos modos.
- [ ] 3.2 (W2, P0) Presentar respuesta/citas, abstención y degradación conservando la guarda S2. Responsable: Williams (E1). Rutas: `tecnologia/app/lib/presentation/documentos_page.dart`, widgets necesarios y pruebas widget propias. Dependencia: W1; construcción con Futures controlados, sin esperar J2/H2/I1. Estimación: 1,75 h. Aceptación: Buscar evidencia/Responder no se solapan, Enter usa modo seleccionado, citas muestran pasaje/página/fuente, error conserva evidencia sin fingir respuesta, abstención limpia la respuesta anterior y reintento restaura consulta y operación. Evidencia: tests de ambos modos y errores, sin HTML/Markdown activo ni configuración interna en la UI.
- [ ] 3.3 (W3, P0) Completar regresión Flutter y documentar los recorridos nuevos. Responsable: Williams (E1). Rutas: tests Flutter, `tecnologia/app/README.md`. Dependencia: W1/W2; no depende de I3 para terminar pruebas aisladas; I3 ejecuta después la aceptación real con su build. Estimación: 1,50 h. Aceptación: éxito/abstención/429/503/504/conexión/timeout, doble evento, borrador, cambio de modo, desmontaje y respuesta tardía; plazas/citas anteriores conservadas; analyze, test y build con lock vigente. Evidencia: comandos, totales y guía; los tests con repositorio doble no se presentan como generación real.

## 4. Jhonathan — entorno y aceptación

- [ ] 4.1 (I1, P0) Preparar un proveedor local aislado y comprobar su perfil/recursos. Responsable: Jhonathan (E4). Rutas: nuevos scripts/perfil operativo en `tecnologia/infra/llm/`, `.env.example`/Compose solo con cambios necesarios y `docs/00-gestion/ejecucion-s3.md` (nuevo). Dependencia: puede empezar inventario/puertos/CPU/RAM y preflight con el plan; fijación y preparación final requieren H1. No requiere H2/J2. Estimación: 1,25 h. Aceptación: servidor y modelo identificados/verificados, descarga y preparación explícitas, contexto/temperatura/límites documentados, salud y consulta técnica nativa reales; sin publicar servicios a Internet, pesos, secretos o cambiar instalaciones ajenas. Evidencia: comandos, hashes, recursos y tiempos de preparación, sin prometer rendimiento desde el tamaño de archivo.
- [ ] 4.2 (I2, P0) Preparar ejecución generativa separada conservando la CI completa anterior. Responsable: Jhonathan (E4). Rutas: `tecnologia/infra/acceptance_generacion.py` (nuevo), pruebas controladas del runner, workflow manual `.github/workflows/sprint-03-generacion.yml` si el runner hospedado resulta viable y guía de I1. Dependencia: I1 para ejecución; puede construir contra D2 con procesos controlados mientras llegan J2/H2/W2. Estimación: 1,25 h. Aceptación: regresión S2 no se omite; la aceptación LLM real es explícita y falla si faltan servicios; los tests unitarios con dobles siguen en pytest normal y los recorridos LLM reales se ejecutan por runner/CLI separado, sin saltos silenciosos ni exigir pesos LLM a la CI antigua. Evidencia: tests del runner y CI/ejecución real al existir, no YAML validado como prueba funcional.
- [ ] 4.3 (I3, P0) Ejecutar el recorrido integrado y conservar evidencia final operativa. Responsable: Jhonathan (E4). Rutas: runner de I2, `.artifacts/s3/aceptacion/` y `docs/00-gestion/ejecucion-s3.md`. Dependencia: I1/I2, H2/H3, J2/J3, W2/W3 y casos/resultados EL1/EL2; documentación se prepara en paralelo. Estimación: 1,50 h. Aceptación: DB/E5/LLM/API/Flutter reales; respuesta/citas y abstención anotadas, fallo real y recuperación del proveedor, continuidad SQL/GET, consulta/operación preservadas y sin duplicados; preparación y latencia separadas, versiones/PID/commit/hashes/capturas y resultados semánticos enlazados. Regresión S2 completa conservada. Evidencia: aprobado/fallido/bloqueado por escenario y entorno, sin presentar dobles o un modo parcial como cierre de S3.

## 5. Elio — casos, evaluador y requisitos

- [ ] 5.1 (EL1, P0) Anotar casos de respuesta y criterios de respaldo/abstención antes de evaluar. Responsable: Elio (E5). Rutas: fixtures nuevas bajo `tecnologia/rag/tests/fixtures/respuestas/`, sin modificar los 19 casos de recuperación ni sus históricos. Dependencia: plan y PDF actual; independiente de backend/LLM. Estimación: 1,25 h. Aceptación: selección trazable a IDs/pasajes actuales con positivos, negativos con distractores, vacío y adversariales; hechos esperados, fuentes y decisión de abstención revisables, sin inventar PDFs autorizados ni respuestas runtime. Evidencia: dataset/hash, rúbrica y pruebas de integridad de pasajes/anotaciones.
- [ ] 5.2 (EL2, P0) Implementar el evaluador de respuestas y ejecutar una evaluación real. Responsable: Elio (E5). Rutas: `tecnologia/rag/tests/evaluation_respuestas/` (nuevo, CLI separada) y `.artifacts/s3/evaluacion/`. Dependencia: EL1 y contrato J1 para construcción con dobles; ejecución real requiere H2/H3 e I1, con DB/E5 propios, sin esperar I3 ni reparar otra computadora. Estimación: 1,75 h. Aceptación: detecta cita falsa, falta de respaldo y abstención indebida; reporta denominadores, salida completa y revisión semántica identificada por afirmación/pasaje, perfil/prompt/dataset/corpus/commit/latencia. Evalúa generador real y conserva pruebas sembradas como dobles; cero incidencias abiertas en suite acotada antes de aceptar. Evidencia: JSON/Markdown y comandos, sin confundir hit@5 con calidad generada.
- [ ] 5.3 (EL3, P0) Documentar trazabilidad, resultados y límites; coordinar el seguimiento con evidencia. Responsable: Elio (E5). Rutas: `docs/01-analisis-de-sistema/03-respuestas-documentales.md` (nuevo), README del evaluador y checklist/estado compartidos bajo su coordinación. Dependencia: EL1/EL2 para resultados finales; puede preparar trazabilidad desde el inicio; la comprobación final de estado requiere PR/evidencias de todos. Estimación: 1,00 h. Aceptación: necesidad → escenarios → casos → resultados, separación de revisión automática/semántica/real, corpus sintético frente a institucional pendiente y limitaciones; actualizar tasks solo contrastando PRs. Evidencia: análisis verificable, enlaces y registro de revisión, sin atribuir horas o firmas no registradas. Su trabajo de desarrollo incluye EL1/EL2, no solo revisar al equipo.

### Avance de Elio registrado el 2026-11-01

Construcción independiente publicada para revisión: EL1 tiene 11 casos y rúbrica
con integridad PDF/pasajes comprobada; EL2 incorpora evaluador separado y 26
pruebas aprobadas con dobles; EL3 aporta análisis, trazabilidad y contraste de PRs.
[Entrega y evidencia](../../../docs/00-gestion/entrega-elio-s3.md).

EL2 real sigue bloqueada: en main `c90b9d9` no hay contrato J1, perfil H1,
servicio H2/H3 ni entorno I1; el último PR contrastado es #23 (planificación).
EL3 final requiere además resultados/evidencias de todos. Las casillas conservan
su estado abierto: no se declara aceptación generativa ni revisión conjunta por
publicar esta construcción. No se alteran estados de tareas de otros autores.

## Workflow follow-up

- Confirmar fechas/disponibilidad; integrar primero este plan y crear ramas cortas
  desde main actualizado. Las ramas sugeridas están en el documento de sprint;
  esta planificación solo crea su rama documental.
- J1/H1 fijan contratos/perfil; W1, EL1 e inventario I1 avanzan en paralelo.
  Cada autor prueba/documenta durante la semana y aporta PR con evidencia.
- Revisar conjuntamente con apoyo de Codex; Elio coordina estado/acta contrastando
  los PRs. No inventar participantes, autorizaciones ni reuniones celebradas.
- Si H1/I1/H3/EL2 no demuestran viabilidad real, registrar bloqueo y acordar ajuste
  explícito; usar reserva antes de ampliar alcance u horas. No cerrar por pasar S2.
- Tras integración y aceptación autorizadas, consolidar/archivar S3 y registrar
  cierre. Esos pasos no son casillas de implementación ni se ejecutan ahora.
