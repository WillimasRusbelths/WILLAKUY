# Sprint 3 — respuestas documentales con citas

**Planificación autorizada por Williams para integrar en main. Implementación:
0/15 tareas; sin funciones generativas entregadas por esta planificación.**
Referencia: una semana, 5 × 6 h = 30 h. Fechas de inicio/fin y disponibilidad real
se confirman con el equipo; no se inventan horas trabajadas ni aprobación institucional.
Se mantiene el flujo de S2: cada autor implementa, prueba y documenta; coordinación
durante la semana y revisión conjunta con apoyo de Codex al cierre.

Cambio OpenSpec: [`sprint-03-respuestas-documentales-citadas`](../../openspec/changes/sprint-03-respuestas-documentales-citadas/proposal.md).
[Diseño y contratos propuestos](../../openspec/changes/sprint-03-respuestas-documentales-citadas/design.md) ·
[Tareas verificables](../../openspec/changes/sprint-03-respuestas-documentales-citadas/tasks.md) ·
[Respuesta documental](../../openspec/changes/sprint-03-respuestas-documentales-citadas/specs/respuesta-documental/spec.md) ·
[Cliente](../../openspec/changes/sprint-03-respuestas-documentales-citadas/specs/cliente-consulta/spec.md) ·
[Operación](../../openspec/changes/sprint-03-respuestas-documentales-citadas/specs/desarrollo-reproducible/spec.md).

## Objetivo y ejemplo de entrega

Que una persona pueda preguntar sobre los documentos y recibir una respuesta
breve respaldada por citas verificables, o una explicación de que no hay evidencia
suficiente. Si falla la generación, debe poder revisar las fuentes recuperadas.

Ejemplo **sintético de aceptación**, no respuesta hardcodeada del producto:
«¿Qué formulario se requiere para postular?» → afirmación sobre DEMO-A y copia
del diploma, con cita a la página 2. «¿Cuál es el correo de mesa de partes?» →
abstención: el PDF no contiene ese correo aunque sí devuelve distractores.

La web mantendrá Buscar evidencia y añadirá Responder. El nuevo POST se especifica
en el diseño; OpenAPI runtime se publica con la implementación de Juan. El GET
actual conserva sus fragmentos, citas y timeout de 15 s. El POST propone un
presupuesto distinto y acotado de 30 s en Flutter, sin aumentar el del GET.

## Base comprobada

Main `2a9dfc150c985563fa5aa6224d3d826bbd64e234`, [S2 cerrado](cierre-s2.md),
17/17 tareas y cero cambios activos antes de esta planificación.
[CI de la base aprobada](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40794960651):
285 pruebas Python + 55 subcasos, 32 Flutter, aceptación real, contenedor y Compose.
Esto acredita S2, no la generación propuesta.

Se inspeccionaron API/schemas/CORS, ciclo RAG, dependencias, repositorio y pantalla
Flutter, las cinco specs consolidadas y el evaluador de 19 casos. No hay generador
implementado: las carpetas llm/prompts son marcadores. El evaluador existente mide
recuperación y citas, no respaldo semántico de respuestas. El modelo E5 y los
históricos se conservan; no hacen falta nuevas tablas ni migraciones en S3.

## Reparto y capacidad

Las estimaciones incluyen pruebas y documentación de cada entrega; los resultados
reales se aportan en PR. Tres casillas por persona no equivalen por sí mismas a
igual dificultad: se distribuyen entregables propios y la misma referencia de horas.

| Integrante | Tareas y entrega propia | Entrega | Coordinación | Reserva | Total |
|---|---|---:|---:|---:|---:|
| E1 Williams | W1 modelos/POST 0,75 h; W2 respuesta/citas/guardas 1,75 h; W3 regresión Flutter y guía 1,50 h | 4 h | 1 h | 1 h | 6 h |
| E2 Henry | H1 perfil/contrato LLM 0,75 h; H2 generación y validador 2 h; H3 fallos/smoke real/guía 1,25 h | 4 h | 1 h | 1 h | 6 h |
| E3 Juanjo | J1 contratos/ejemplos 0,75 h; J2 integración API 2 h; J3 regresión SQL/HTTP y arquitectura 1,25 h | 4 h | 1 h | 1 h | 6 h |
| E4 Jhonathan | I1 entorno/perfil real 1,25 h; I2 runner/CI 1,25 h; I3 aceptación y evidencia 1,50 h | 4 h | 1 h | 1 h | 6 h |
| E5 Elio | EL1 casos/rúbrica 1,25 h; EL2 evaluador y evaluación real 1,75 h; EL3 análisis/trazabilidad 1 h | 4 h | 1 h | 1 h | 6 h |
| Equipo | 15 tareas propuestas | **20 h** | **5 h** | **5 h** | **30 h** |

Elio desarrolla casos, tests y un evaluador; no queda limitado a revisar o marcar
lo ajeno. Cada integrante conserva sus pruebas. Elio coordina el checklist y estado
contrastando esas evidencias, dentro de la coordinación compartida. Las 5 h de
reserva no son trabajo ya asignado ni permiso para ampliar el alcance sin acordarlo.

## Qué puede empezar cada uno y qué lo bloquea

| Persona | Puede empezar con el plan integrado | Dependencia para completar integración real |
|---|---|---|
| Williams | W1 sobre el contrato D2 y transporte de pruebas; después W2/W3 con Futures controlados | J1 congela contrato; J2/H2/I1 para el recorrido real I3. Su suite propia no espera I3 |
| Henry | H1 fija perfil y coordinación con J1; H2 con retriever/generador controlados en tests | I1 para smoke real H3; no espera Flutter ni la aceptación I3 |
| Juanjo | J1; J2 con servicio inyectado de pruebas y contratos del diseño | H2 e I1 para integración, H3 para regresión final J3; no espera I3 para probar backend |
| Jhonathan | Inventario de CPU/RAM/puertos y preflight I1; diseño de runner sobre D2 | H1 para fijar/probar proveedor; I3 requiere I1/I2, H2/H3, J2/J3, W2/W3 y EL1/EL2 |
| Elio | EL1 usando el PDF/casos actuales; luego evaluador EL2 con salidas controladas | H2/H3 e I1 para evaluación real; no espera I3. EL3 contrasta resultados/PRs antes del cierre |

**Orden de trabajo, no calendario ni cadena que impida construir en paralelo:**

1. Plan en main → J1/H1 y, en paralelo, W1, EL1 e inventario I1.
2. Con contrato/perfil fijados → H2, J2 con dobles, W2/W3, evaluador EL2 y entorno I1/I2.
3. Con proveedor real disponible → H3, integración real de J2/J3 y evaluación EL2.
4. Con componentes y casos verificados → I3, contraste documental EL3 y revisión conjunta.

Las dependencias completas/criterios de cada casilla están en tasks.md. Un resultado
con un doble permite construir y detectar fallos, pero no cierra una dependencia real.
Cualquier integrante puede usar servicios propios aislados y documentados; nadie
necesita esperar que otra persona repare su computadora para avanzar sus pruebas.

## Límites y decisiones compartidas

| Decisión propuesta | Responsable de coordinar | Regla para implementación |
|---|---|---|
| POST y schemas/errores/CORS, contrato interno | Juanjo | Congelar J1 con consumidores; publicar OpenAPI con J2/J3, no anunciar runtime inexistente |
| Modelo/servidor/parámetros/prompts | Henry con Jhonathan | Perfil local inicial Ollama + candidato Qwen2.5 1.5B Q4_K_M; fijar identidad completa, preparar y medir antes de aceptar |
| Servicio de respuesta y validación de citas | Henry | Una llamada como máximo; no inventar fuentes ni tocar el evaluador de recuperación |
| Dominio, HTTP y UX Flutter | Williams | Guarda compartida; citas como texto seguro; POST 30 s, GET 15 s |
| Casos, evaluación y estado compartido | Elio | Casos y rúbrica antes de medir; revisión semántica identificada; checklist según evidencia |
| Entorno, Compose/ejemplo, runner y workflow | Jhonathan | Proveedor en entorno propio, preparación explícita y regresión S2 intacta |
| Manifiestos/dependencias y lockfiles | Juanjo | Coordinar `httpx` runtime si se usa; no actualizar versiones por conveniencia |
| C4 actual y sus editables | Juanjo | Actualizar imagen/fuente juntas al implementar la frontera LLM, no dibujarla como entregada ahora |

La inferencia local evita que la planificación dependa de una cuenta/API de pago.
No se afirma que el candidato cumpla latencia, RAM ni calidad: H1/I1/H3/EL2 deben
comprobarlo. No se descargan modelos ni se contratan servicios al publicar este plan.
Si no pasa, registrar incidencia y ajustar explícitamente el perfil dentro de la
reserva; si cambia alcance, límites o capacidad, acordar la revisión del plan.

Presupuestos de diseño: LLM 20 s, operación 25 s, POST Flutter 30 s; un cupo de
generación por proceso y un worker de referencia. Son límites propuestos para
pruebas, no SLO medidos. El resto del sistema conserva sus contratos.

## Ramas y PR de implementación

Desde main después de integrar este plan. Una rama corta puede agrupar las tres
tareas relacionadas de una entrega, con evidencia individual por casilla; dividirla
si crece o si conviene integrar primero contrato/perfil. No son ramas permanentes
por integrante y no se crean todas durante esta planificación.

| Entrega | Rama sugerida |
|---|---|
| W1–W3 | `feat/s3-w1-w3-respuesta-flutter` |
| H1–H3 | `feat/s3-h1-h3-generacion-local` |
| J1–J3 | `feat/s3-j1-j3-api-respuestas` |
| I1–I3 | `chore/s3-i1-i3-aceptacion-generativa` |
| EL1–EL3 | `test/s3-el1-el3-evaluacion-respuestas` |

Cada clon actualiza main y crea su rama; no reinicializar OpenSpec ni herramientas,
no usar ramas viejas de S2 ni crear worktrees por defecto. No hacer push directo a
main. Los PR de implementación se revisan/verifican e integran por el flujo autorizado.
Publicar este plan no autoriza a dar por ejecutadas las tareas: el integrante inicia
su sección cuando solicite implementarla.

## Aceptación y definición de cierre

- Pregunta positiva: respuesta generada real y citas a hechos/pasajes correctos.
- Negativo con distractores y corpus vacío: abstención correcta; no solo abstenerse
  siempre, porque los positivos también deben aprobar.
- Cita falsa, afirmación no respaldada, formato inválido y abstención indebida:
  detectados en tests/evaluación, sin mezclar validación estructural con semántica.
- LLM detenido y recuperado: error con evidencia confiable, SQL/GET operativos y
  reintento de consulta/operación conservadas; fallos controlados se identifican.
- Interacción: un envío, estados limpios, respuesta tardía/desmontaje seguros y
  regresión de plazas/citas S2, sin modificar los 15 s del GET.
- Ejecución real reproducible: perfil/digests, prompt/dataset/corpus, versiones,
  commit, parámetros, tiempos separados y revisor semántico identificados.
- Todas las casillas verificadas y PR integrados; acta real, actualización coordinada
  de estado y después consolidación/archivo OpenSpec. No cerrar con solo dobles,
  YAML válido o CI S2 verde; no atribuir reunión ni firmas no registradas.

Se conservará la CI actual. La aceptación generativa será un runner/CLI explícito
separado y fallará si faltan servicios. Puede ejecutarse mediante workflow manual
con perfil fijado si es viable, o en entorno propio con artefactos verificables;
el cierre requiere esa evidencia real en cualquiera de los casos.

Fuera de la semana: chat con memoria, SQL conversacional, grafo/agentes, OCR,
Android/WhatsApp, ampliación institucional sin autorización y despliegue público.
Permanecen en backlog. Corpus sintético y tamaño pequeño limitan las conclusiones.

## Avance individual de Elio — 2026-11-01

[Entrega EL1–EL3](entrega-elio-s3.md): casos/rúbrica y evaluador separado con
26 pruebas aisladas aprobadas; análisis y seguimiento documentados. Se propone
para revisión en su rama, sin cierre conjunto. La evaluación real EL2 está
bloqueada por J1 y H1/H2/H3/I1 ausentes en la base `c90b9d9`; EL3 final
espera evidencia de todos. Se mantienen 0/15 tareas aceptadas: implementación
parcial verificable no equivale a cierre. Los resultados sembrados no miden LLM.

## Validación de la planificación

OpenSpec 1.14.1: propuesta, tres deltas, diseño y tareas creados; 15 tareas abiertas.
Se validan estructura estricta, enlaces, estimaciones, dependencias sin ciclos y
preservación de fuentes/lockfiles/especificaciones consolidadas/históricos. La CI
asociada al PR verifica regresión de la base; no demuestra generación S3 todavía.
