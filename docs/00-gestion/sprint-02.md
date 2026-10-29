# Sprint 2 — estabilización de la consulta documental

**Estado: cerrado técnicamente, 17/17 tareas verificadas.**
Integración funcional: [PR #21](https://github.com/WillimasRusbelths/WILLAKUY/pull/21).
Resultado y procedencia: [acta de cierre](cierre-s2.md) y [ejecución](ejecucion-s2.md).
Williams delegó a Codex completar, corregir, integrar y revisar el cierre; no se
atribuye reunión de los cinco ni horas humanas no registradas. El contenido que
sigue conserva el plan y sus comprobaciones históricas del 21 de octubre; sus
frases de «propuesto/no implementado» describen ese momento de planificación.

Una semana, sin fechas de inicio/fin ni disponibilidad confirmadas. Este documento
registra la solicitud del usuario; no atribuye aprobación humana del plan,
dedicación trabajada ni autorización institucional.

Cambio SDD: [`sprint-02-estabilidad-consulta-documental`](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/proposal.md).
Consultar su [diseño y contratos propuestos](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/design.md),
[tareas verificables](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/tasks.md)
y deltas de [motor](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/specs/recuperacion-documental/spec.md),
[cliente](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/specs/cliente-consulta/spec.md)
y [operación](../../openspec/changes/archive/2026-10-28-sprint-02-estabilidad-consulta-documental/specs/desarrollo-reproducible/spec.md).

## Base y evidencia disponible

Se comprobó el 2026-10-21, America/Lima: `main` y `origin/main` en
`b3413ee1fdb8df4925f7ff9c2fb131b5a5da23c2`, sin cambios locales y sin divergencia
tras fetch. No hizo falta fast-forward. Se creó únicamente
`docs/planificacion-sprint-02`; no existía previamente. OpenSpec 1.14.1 no tenía
cambios activos; se creó un solo cambio de sprint. Bootstrap se conserva mediante
la etiqueta `archivo/bootstrap-willakuy`.

| Estado | Evidencia / implicación para S2 |
|---|---|
| S1 integrado y archivado | [Cierre histórico](cierre-s1.md); preservarlo, no reabrir sus tareas |
| Herramienta SQL entregada por PR #9 y consolidada por PR #10 | [Contrato](../api/asistente-sql-interface.md), [evidencia](evidencia-herramienta-sql-juan.md) y [spec vigente](../../openspec/specs/consulta-sql-asistente/spec.md); probar regresión, no implementarla de nuevo |
| Flutter ya tiene carga/vacío/error/reintento | `documentos_page.dart`, `widgets/async_result.dart`; extender guardas y coherencia |
| El reintento ya usa la consulta enviada aunque se edite un borrador | Test widget existente; ampliar a coherencia del texto visible y bloqueo, no reimplementar la selección de consulta |
| Modelo diferido y petición limitada a 15 s | `embeddings/__init__.py`, `http_consulta_repository.dart`; preparar explícitamente, sin aumentar timeout como solución única |
| La API crea/retiene el proveedor al buscar, salud consulta DB | `backend/api.py`; separar preparación documental de salud SQL |
| Evaluador existente y 18 casos | `tecnologia/rag/tests/evaluation/`, fixtures; ampliar brechas, no crear otro evaluador |
| Brechas concretas de casos | Falta pasaje esperado de la advertencia de no ejecución en página 3 y negativo sobre correo de mesa de partes; los controles de cita/versión/página incorrecta ya tienen tests |
| Timeout local de primera búsqueda y posterior DB inaccesible en 55432 | Evidencia histórica del trabajo local y cierre SQL; no nuevas reproducciones aquí ni causa común demostrada |
| CI de S1/SQL aprobada previamente | Evidencia histórica; no acredita el comportamiento propuesto de S2 |

No se ejecutaron pruebas funcionales ni se arrancaron/repararon servicios durante
esta planificación. Se inspeccionaron código, tests y contratos; la reproducción
de problemas pendientes corresponde a tareas explícitas y no a suposiciones.

## Objetivo y alcance de la semana

Estabilizar la consulta documental desde el arranque de la API, mejorar la
interacción pendiente en Flutter y verificar recuperación/citas y regresiones
mediante ejecución reproducible con servicios reales.

El mínimo propuesto incluye preparación E5 por proceso y reutilización, control de
concurrencia/fallo, disponibilidad documental, SQL independiente, una solicitud
Flutter por pantalla y reintento coherente. Se añaden evaluación incremental y
documentación mínima por responsable, diagnóstico DB y aceptación fría/reinicio.
Las fechas se fijan al confirmar disponibilidad; no hay sprints separados por persona.

Quedan fuera: generación LLM, conexión conversacional a SQL, OCR, Android,
WhatsApp y despliegue institucional. Se mantienen en el backlog del MVP1, no como
capacidades eliminadas. No se prevén nuevas dependencias, versiones ni migraciones.

## Reparto y capacidad orientativa

Los IDs de la tabla son alias de las casillas numeradas en `tasks.md`. Allí constan
para cada tarea responsable único, rutas, dependencias, estimación, aceptación y
evidencia. El orden dentro de una persona sigue sus dependencias; no representa
días ni fechas comprometidas. P0 protege el recorrido principal; P1 completa la
documentación mínima, sin trasladar pruebas de cada autor al cierre.

| Integrante | Trabajo de entrega, pruebas y documentación | Entrega | Coordinación y cierre | Reserva | Referencia total |
|---|---|---:|---:|---:|---:|
| E1 Williams | W1 guardas/coherencia 1,50 h; W2 reintento/regresión 1,50 h; W3 organización/recorridos 1 h | 4 h | 1 h | 1 h | 6 h |
| E2 Henry | H1 preparación/concurrencia 2 h; H2 disponibilidad/modelo real 1,25 h; H3 ciclo RAG 0,75 h | 4 h | 1 h | 1 h | 6 h |
| E3 Juanjo / Juan Josué | J1 contratos 0,50 h; J2 composición 1,75 h; J3 regresión 0,75 h; J4 arquitectura/C4 1 h | 4 h | 1 h | 1 h | 6 h |
| E4 Jhonathan | I1 diagnóstico/recuperación DB 1 h; I2 arranque/CI 0,75 h; I3 aceptación fría/reinicio 1,50 h; I4 evidencia 0,75 h | 4 h | 1 h | 1 h | 6 h |
| E5 Elio | EL1 casos 1,25 h; EL2 evaluación real 1,50 h; EL3 análisis/corpus/limitaciones 1,25 h | 4 h | 1 h | 1 h | 6 h |
| Equipo | 17 tareas pequeñas; ninguna completada | **20 h** | **5 h** | **5 h** | **30 h** |

Estimaciones de trabajo humano propuesto, no medición ni compromiso. Dentro de la
hora de coordinación: referencia de 20 min de acuerdo/contratos, 30 min de revisión
conjunta semanal con Codex y 10 min de seguimiento. Ajustar con disponibilidad real.
La reserva no es trabajo asignado ni una casilla terminada por existir.

Si un bloqueo o la disponibilidad reduce capacidad, comunicarlo antes de ampliar
horas: priorizar preparación, continuidad SQL, guardas, tests y aceptación real;
limitar documentos al mínimo y trasladar diagramas adicionales/corpus institucional
al backlog. Si ni siquiera el mínimo cabe, acordar un recorte explícito del plan
y mantener los escenarios pendientes; no declarar el sprint completo por usar dobles.

## Contratos propuestos y trabajo paralelo

El diseño D1–D3 fija la conexión antes de implementar: Henry expone preparación
asíncrona idempotente y comprobación documental sin codificación; Juanjo crea una
tarea al entrar en lifespan sin bloquear SQL, conserva el proveedor por proceso y
publica `GET /api/v1/documentos/disponibilidad`. Retorna 200 `estado: disponible`
solo tras preparación y lectura compatible del almacenamiento; en preparación o
fallo, 503 con `Error` existente. Corpus vacío sigue disponible. Las búsquedas
conservan entrada/salida y errores 422/503; SQL y `/salud` mantienen semántica.

La nueva ruta y métodos están **propuestos aquí**, no incorporados a contratos
runtime todavía. Juanjo los coordina/publica con tests y backend; ninguna persona
los renombra o modifica unilateralmente. Flutter conserva `buscar` y sus 15 s,
sin polling nuevo. El operador/aceptación espera disponibilidad; antes de ella
Flutter recibe error recuperable. Modelo fallido se recupera con corrección y
reinicio; DB caída puede recuperarse sin recargar el modelo residente.

Cada integrante puede preparar y usar su propio PostgreSQL 16/pgvector aislado
siguiendo la [guía vigente](arranque-s1.md), con proyecto, puerto y configuración
local propios, sin modificar datos ajenos ni compartir secretos. H2 y EL2 necesitan
DB/modelo reales disponibles y verificados, pero no que Jhonathan repare PostgreSQL
en otra computadora. Lo mismo aplica a la regresión SQL propia de J3: cada PR
registra el entorno y aporta sus resultados, sin presumir disponibilidad.

I1 conserva su objetivo de recuperar y comprobar el entorno de aceptación
integrado de I3. Las pruebas reales ejecutadas en entornos individuales permiten
avanzar H2/EL2/J3, pero no sustituyen esa recuperación ni la aceptación integrada.

| Frente | Puede avanzar sin otra implementación | Dependencia para integración real |
|---|---|---|
| H1/H2 | Encoder/modelo y store con dobles propios en tests, conforme al diseño | J1 coordinación; H2 necesita manifiesto y PostgreSQL 16/pgvector reales disponibles, incluido entorno propio aislado, sin depender de I1 en otra computadora |
| J2/J3 | Lifespan/errores con proveedor controlado de tests y preparación bloqueada/fallida | H1/H2 reales y PostgreSQL 16/pgvector real, incluido entorno propio aislado para regresión SQL |
| W1/W2 | Repositorio doble con Future controlado, respuestas 503/timeout y citas | API de J2 y aceptación I3 para el recorrido completo |
| I1/I2 | Inspección segura del servicio, guía y secuencia de espera | J1 confirma la ruta; su ejecución espera J2/H2 |
| EL1/EL3 | Casos/análisis/inventario de autorización con corpus sintético | EL2 requiere DB/modelo reales disponibles, incluido entorno propio aislado, sin depender de I1 en otra computadora; corpus institucional es dependencia separada |
| I3/I4 | Diseñar escenarios/runner y pruebas de control de procesos | I1/I2 + H1/H2 + J2/J3 + W1/W2 + EL1/EL2 para evidencia final |

Orden de integración: plan en main → coordinación J1 → motor H1/H2 → backend
J2/J3 con contratos runtime → Flutter W1/W2 (puede construirse en paralelo) →
aceptación I3 y contraste EL2 → documentación final/evidencia y revisión conjunta.
I1 recupera y comprueba el entorno de aceptación integrado requerido por I3;
no bloquea H2/EL2/J3 si disponen de servicios reales aislados propios ni la
construcción con dobles de prueba. Cada ejecución registra cuál entorno comprobó.
La documentación avanza con cada componente, no espera a I3 para comenzar.

## Propiedad de archivos compartidos

| Archivo o área | Único responsable de coordinar cambios | Regla |
|---|---|---|
| OpenAPI, `docs/api/rag-interface.md`, schemas/config backend | Juanjo | Consultar a consumidores durante la semana; publicar con pruebas de contrato |
| Motor RAG y configuración interna | Henry | Mantener interfaz acordada; no editar casos/evaluador de Elio |
| Flutter y su configuración local de desarrollo | Williams | No introducir contratos HTTP ni dependencias por cuenta propia |
| Compose, `.env.example` infra, runner compartido y workflow | Jhonathan | Coordinar con Juanjo/Henry; no modificar `.env` ajenos ni secretos |
| Migraciones Alembic compartidas | Juanjo | No se necesitan en S2; cualquier necesidad obliga a revisar el alcance antes |
| `uv.lock`, `pubspec.lock` y manifiestos de dependencias | Juanjo coordina | Sin cambios previstos; no actualizarlos para resolver fallos de entorno |
| Plan OpenSpec, `tasks.md` compartido, estado del sprint, reglas vigentes y acta de cierre | Elio | Coordina actualizaciones contrastando resultados/evidencia de cada PR; los autores no editan simultáneamente el checklist desde sus ramas |
| `docs/img/*` y editables de C4 contexto/contenedores | Juanjo | Imagen y fuente juntas en el mismo cambio |

Cada integrante entrega resultados y evidencia en su PR. Elio coordina la
actualización del `tasks.md` compartido y del estado del sprint, contrastando esa
evidencia. Los autores canalizan sus resultados a Elio para esa actualización
coordinada; no editan simultáneamente el checklist desde sus ramas individuales.

Cada integrante trabaja en su clon con ramas cortas por tarea desde **main después
de integrar el plan**, no desde esta rama documental ni desde ramas históricas.
Nombres propuestos; **no creados ahora**:

| Tareas | Rama sugerida |
|---|---|
| W1, W2, W3 | `feat/s2-w1-consulta-pendiente`, `test/s2-w2-reintento-flutter`, `docs/s2-w3-flutter` |
| H1, H2, H3 | `feat/s2-h1-preparacion-e5`, `test/s2-h2-disponibilidad-rag`, `docs/s2-h3-ciclo-rag` |
| J1–J3, J4 | `feat/s2-j1-j3-arranque-documental`, `docs/s2-j4-arquitectura-integrada` |
| I1, I2, I3, I4 | `fix/s2-i1-postgres-local`, `chore/s2-i2-arranque`, `test/s2-i3-aceptacion-fria`, `docs/s2-i4-ejecucion` |
| EL1, EL2, EL3 | `test/s2-el1-casos-recuperacion`, `test/s2-el2-evaluacion-real`, `docs/s2-el3-requisitos-corpus` |

J1–J3 se integran como unidad compatible para que el inventario HTTP no quede
incoherente; duración estimada total de 3 h, manteniendo tareas verificables.
Si una tarea solo cambia configuración local ignorada, su rama solo lleva el
diagnóstico/documentación reproducible, nunca credenciales. No crear worktrees.

## Documentación mínima y diagramas

`docs/02-arquitectura-software/backend-s1.md` registra una entrega independiente
histórica. Se conserva intacta y se enlaza desde la nueva vista integrada; sus
pendientes antiguos no deben describirse como estado actual. También se preservan
cierre/evidencias S1, reportes históricos y ambos cambios archivados.

| Responsable | Documento previsto durante implementación | Contenido mínimo |
|---|---|---|
| Elio | `docs/01-analisis-de-sistema/02-estabilizacion-documental.md` | Necesidades, trazabilidad de casos, corpus/autorización y límites; referencias a evaluación real |
| Juanjo | `docs/02-arquitectura-software/arquitectura-integrada.md` y contratos | Vista vigente integrada, estados/límites y C4 contexto/contenedores |
| Henry | `tecnologia/rag/README.md` | Diseño interno, preparar/comprobar/buscar, verificación, concurrencia y fallos |
| Williams | `tecnologia/app/README.md` | Organización del cliente, recorridos, estados y reintento de consulta |
| Jhonathan | `docs/00-gestion/ejecucion-s2.md` y guía operativa vigente | Diagnóstico DB, arranque/espera, reinicio, comandos/resultados y limitaciones |

No se crean esos documentos de implementación ahora para llenarlos con contenido
genérico; sus tareas exigen describir lo realmente entregado. Las rutas son previstas.

Convención obligatoria, también en AGENTS:

1. Exportar PNG o SVG a `docs/img/`; editable a `docs/img/editables/`, sin crear
   otra carpeta `imagenes`. Nombre base descriptivo, igual y sin espacios.
2. Mostrar la imagen con ruta relativa desde el documento y enlazar el editable;
   actualizar ambos juntos. Cada diagrama tiene un responsable único.
3. Comprobar que existen los archivos, los enlaces resuelven y GitHub muestra la
   imagen y permite abrir/descargar la fuente. Antes de publicar solo puede
   verificarse resolución local; registrar visualización remota como pendiente.
4. Crear una carpeta vacía no acredita un diagrama. No cambiar históricos para
   aplicarles retroactivamente esta convención.

Parejas mínimas previstas, responsabilidad de Juanjo: `contexto-willakuy.svg` /
`contexto-willakuy.drawio` y `contenedores-willakuy.svg` /
`contenedores-willakuy.drawio` en los directorios indicados. C4 contexto delimita
usuarios/sistema/fuentes; contenedores muestra Flutter, API modular con RAG local
y PostgreSQL/pgvector, no un microservicio RAG ni un LLM ya implementado.

Ejemplo de inclusión **para cuando existan los archivos**, desde arquitectura:

```markdown
![Contenedores de WILLAKUY](../img/contenedores-willakuy.svg)

[Fuente editable](../img/editables/contenedores-willakuy.drawio)
```

No se ha generado ningún diagrama ni se ha verificado su visualización remota
durante esta planificación. C4 componentes/código, secuencias adicionales y vista
de despliegue institucional permanecen en backlog.

## Aceptación y cierre semanal propuestos

Cada autor ejecuta sus tests durante la semana. Al cierre, revisión conjunta de
los cinco con apoyo de Codex: Elio coordina el acta, sin atribuir asistentes,
aprobaciones ni resultados antes de que ocurran. No hay revisor individual obligatorio.
Los resultados y la evidencia llegan en los PR de cada integrante; Elio los
contrasta para coordinar la actualización del checklist y del estado del sprint.
Las reglas de protección de GitHub y la autorización de integración siguen vigentes.

| Escenario de cierre | Evidencia exigida |
|---|---|
| Arranque frío | PID nuevo sin E5 residente, artefactos locales verificados, preparación automática medida, SQL operativo mientras prepara |
| Primera búsqueda tras disponibilidad | Endpoint documental 200 antes de buscar; primera búsqueda de ese proceso desde Flutter sin precalentar por HTTP; página/pasaje/cita reales y timeout cliente de 15 s conservado |
| Interacción pendiente | Una petición ante botón/Enter repetidos, consulta bloqueada y coherente, sin resultado anterior atribuido a otra consulta |
| Reinicio y recuperación | Nuevo PID, nueva preparación, consulta conservada/reintento; no reutilizar el proceso anterior como prueba fría |
| Modelo ausente/alterado | 503 documental seguro, sin falsa disponibilidad; SQL conserva servicio con DB viva; corrección y reinicio recuperan |
| DB local y fallo controlado | Causa diagnosticada; pruebas en DB temporales propias, caída/restauración solo de ellas; modelo residente no se recarga por fallo DB |
| Evaluación | Reportes cargado/vacío, hashes, casos/denominadores/citas/distractores y fallos; ninguna abstención generativa o umbral inventado |
| Regresión | Suites reales Python/SQL/E5, Flutter análisis/tests/build, navegador, Compose/imagen y CI aplicables; no sustituirlas por validación documental |
| Documentación | Descripciones vigentes y ejemplos ejecutados, históricos intactos, parejas de diagramas y enlaces revisados |

Separar tiempo de preparación, espera operativa y latencia de consulta; conservar
datos de ejecución/hardware y el límite operativo propuesto del runner (120 s,
configurable, sin llamarlo SLO). No calentar manualmente la API antes de una prueba
fría, no aumentar el timeout como única corrección y no presentar recuperación como
generación. No hay metas nuevas de calidad/abstención sin línea base/acuerdo.

Comandos previstos para implementación, **no resultados de esta planificación**:

```bash
uv sync --locked --all-packages --group acceptance
uv run --no-sync ruff check tecnologia
uv run --no-sync ruff format --check tecnologia
uv run --no-sync python -m tecnologia.infra.test_python
uv run --no-sync python -m unittest discover -s tecnologia/infra/dev -p 'test_*.py' -v
uv run --no-sync python -m unittest discover -s tecnologia/rag/tests/evaluation -p 'test_*.py' -v
```

Desde `tecnologia/app/`: restauración `flutter pub get --enforce-lockfile`,
`flutter analyze --no-pub`, `flutter test --no-pub` y build web según la guía.
Después, desde raíz, `uv run --no-sync python -m tecnologia.infra.acceptance
--output .artifacts/s2/acceptance` con DB/modelo reales configurados y web construida.
Compose config, imagen API y workflow se comprueban con la configuración local de
pruebas sin publicar secretos; modos `--without-model` son parciales.

El acta distinguirá aprobado/fallido/bloqueado, ejecución nueva frente a CI previa,
comandos/commit y evidencia. Cualquier bloqueo que impida aceptación real mantiene
el cierre pendiente. Integración, consolidación y archivo requieren sus pasos
posteriores autorizados; esta rama no hace commit, push, merge ni marca tareas.

## Supuestos, bloqueos y backlog conservado

Supuestos: stack/lockfiles actuales, CPU local y un worker, corpus sintético S1
disponible y configuración local propia. Hay que confirmar horas/fechas y equipo
de referencia. Cada integrante comprueba la disponibilidad de sus servicios reales
aislados y del manifiesto verificable para sus pruebas; H2/EL2 no dependen de una
reparación en otra computadora. I1 comprueba la recuperación del entorno de
aceptación integrado requerido por I3. Ninguna disponibilidad se presume aprobada aquí.

Para usar corpus institucional hacen falta archivos o acceso permitido, URL/título,
alcance/procedencia de autorización, restricciones y responsable de validarla.
Sin ello Elio registra pendiente y continúa con sintéticos. No hacen falta claves
LLM, Firebase ni servicios de pago para este sprint.

Backlog fuera de la referencia de 30 h: lote/ingesta/evaluación institucional
multidocumento, documentación exhaustiva/Overleaf, C4 componentes/código y diagramas
adicionales, despliegue institucional y respaldos de piloto; generación LLM con
citas/abstención y conexión conversacional SQL, OCR, Android y WhatsApp. Se mantienen
las prioridades generales del MVP1; se vuelven a estimar antes de incorporarlos.

## Validaciones de esta planificación

Ejecutadas localmente con OpenSpec 1.14.1, sobre esta rama documental:

| Comprobación nueva | Resultado |
|---|---|
| `openspec list --json` | Un cambio activo, S2, **0/17 tareas** completadas |
| `openspec status --change sprint-02-estabilidad-consulta-documental` | Propuesta, specs, diseño y tareas presentes; no acredita implementación |
| `openspec doctor --json` | Raíz saludable, sin incidencias |
| `openspec validate --all --strict --no-interactive` | Cinco specs vigentes y cambio S2 aprobados: **6/6** |
| `git diff --check` | Aprobado |
| Inspección adicional de documentos de planificación y README | Whitespace, YAML, enlaces locales, campos de tareas y sumas: correctos; tres deltas, 10 requisitos y 30 escenarios |
| Protección de alcance | Código, versiones/lockfiles, contratos runtime, specs consolidadas e históricos sin cambios |
| Pruebas funcionales y CI de S2 | No ejecutadas: solo planificación, sin implementación ni push |
| Diagramas y visualización GitHub | Planificados, todavía no creados ni publicados; comprobación remota pendiente |

El estado completo de artefactos no equivale a tareas completadas. Quedan por
revisar el plan y la disponibilidad humana antes de solicitar implementación.
