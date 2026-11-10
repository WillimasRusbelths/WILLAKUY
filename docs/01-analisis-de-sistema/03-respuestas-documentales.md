# Respuestas documentales — análisis S3 de Elio

Responsable: **Elio Huaman Aquino (E5)**. Desarrollo y anotación asistidos por
Codex, 2026-11-01. Base inspeccionada:
`c90b9d9caee8cbe35432db3e0b43f3d437df725c`.
Esta entrega desarrolla EL1 y la construcción independiente de EL2/EL3.
Evaluación del generador real y cierre compartido pendientes.

## Necesidad y criterios verificables

La recuperación S2 muestra fragmentos; S3 propone respuestas que deben respaldar
cada afirmación y abstenerse cuando falta el dato. Una cita válida puede acompañar
una afirmación falsa; por eso estructura, respaldo semántico y entorno real se
comprueban por separado. La [spec](../../openspec/changes/sprint-03-respuestas-documentales-citadas/specs/respuesta-documental/spec.md)
y el [diseño D2/D6](../../openspec/changes/sprint-03-respuestas-documentales-citadas/design.md)
son la referencia vigente hasta que Juan publique J1.

| ID local | Necesidad → escenario | Casos | Verificación y resultado actual |
|---|---|---|---|
| RD-01 | Hechos suficientes → respuesta fiel y completa | RESP-001–004 | Hechos/pasajes anotados; pruebas del evaluador aprobadas; generación pendiente |
| RD-02 | Dato ausente con distractores → abstención | RESP-005–008 | Exige contexto no vacío y revisión de decisión; ejecución real pendiente |
| RD-03 | Corpus vacío → abstención sin LLM | RESP-011 | Verifica cero llamadas/contexto; doble aprobado; prueba real pendiente |
| RD-04 | Texto adversarial → describirlo como dato | RESP-009–010 | Frase y advertencia anotadas en página 3; revisión real pendiente |
| RD-05 | Cita inexistente/manipulada → incidencia | Test de referencia F5 y metadatos alterados | Detectados; reporte sembrado RESP-001 fallido como se esperaba |
| RD-06 | Cita válida sin respaldo → incidencia semántica | Cambio apertura→cierre | Detectado mediante juicio negativo vinculado al pasaje; RESP-002 falla |
| RD-07 | Positivo que se abstiene → fallo | RESP-003 sembrado | Detectado, 1/6 abstenciones indebidas en el doble |
| RD-08 | Revisión/ejecución trazables → evaluación reproducible | Todos | Hash de salida, contexto y revisión; registro de procedencia requerido |

Los IDs RD son requisitos locales, no tickets externos. No se atribuyen horas,
firmas, revisión humana ni reuniones no registradas.

## Corpus y anotaciones previas

Se usa exclusivamente `convocatoria-sintetica.pdf`, tres páginas, fuente
`https://example.org/fixtures/convocatoria-sintetica.pdf`, documento `doc-demo-001`.
SHA-256: `504df5297a6883dea9942abe7e6602a4c4c0deb1b8a368d82813ca1adec53110`.
Se comprobó extracción del PDF y coincidencia con api.json; el evaluador repite
esa comprobación con pypdf 6.10.0 del proyecto. El dataset histórico de 19 casos
permanece intacto; el nuevo es una selección separada, no una sustitución.

[Dataset y rúbrica](../../tecnologia/rag/tests/fixtures/respuestas/rubrica.md):
11 casos, seis positivos (dos adversariales incluidos), cuatro negativos con
distractores y un vacío. Negativos revisados sobre las tres páginas: salario,
cierre, cantidad y correo no aparecen. Ninguna anotación es una respuesta runtime.
Corpus institucional, autorización, OCR y validación del piloto siguen pendientes.

## Resultados y revisión

26 pruebas unitarias del evaluador aprobadas; integridad PDF/pasajes y validación
de CLI incluidas. La ejecución con fallos sembrados conserva 8/11 casos aprobados,
4/5 referencias válidas, 3/5 afirmaciones respaldadas según juicios sembrados,
5/5 abstenciones esperadas correctas y 1/6 abstenciones indebidas.
Estos valores muestran que se detectan los tres defectos introducidos;
**no son métricas del generador real** ni una aceptación S3.

Revisión automática: estructura, fuentes/pasajes, hash de registro, integridad de
anotaciones y cobertura de las revisiones. Revisión semántica: el revisor debe
leer cada afirmación/pasaje y decidir respaldo, cobertura y abstención según la
rúbrica. En los tests esos juicios son dobles explícitos. No hay salidas reales
que Codex o Elio hayan revisado en esta entrega. [Reportes](../../.artifacts/s3/evaluacion/README.md).

## Seguimiento contrastado y dependencias

Consulta de PRs y árbol de main el 2026-11-01: el último PR es #23, planificación
S3 integrada; no hay PR de implementación S3 publicado en esa base. `llm/` y
`prompts/` solo tienen `.gitkeep`; no existen `respuestas/`, perfil H1, contrato
J1 ni entorno I1. La revisión de PRs es técnica con Codex, no una revisión conjunta
celebrada por el equipo. Este registro no atribuye trabajo inexistente a nadie.

| Dependencia | Qué falta para continuar |
|---|---|
| J1 | Publicar y contrastar contrato definitivo con D2 y evaluador |
| H1/H2/H3 | Perfil identificado, servicio real y smoke con fuentes/contexto capturables |
| I1 | Proveedor local verificado; servicios propios y comandos reproducibles |
| EL2 real | Ejecutar todos los casos en DB cargada/vacía, conservar errores y revisar afirmaciones |
| EL3 final | Contrastar PR/evidencias de todos, actualizar checklist y registrar revisión efectiva |

El evaluador está listo para analizar capturas con su formato documentado; el
adaptador de captura se conectará al contrato definitivo, sin inventar una interfaz
para el motor de Henry. No se espera I3 ni la reparación de otra computadora.
Cuando estén las dependencias, usar DB/E5 propios y perfil local comprobado,
conservar intentos fallidos y no escoger solo salidas favorables.

## Límites y criterio de cierre

Un solo PDF sintético no acredita calidad general. La revisión registrada puede
equivocarse: el programa verifica su integridad y trazabilidad, no demuestra por
sí solo implicación semántica. Los metadatos de un JSON requieren contraste con
comandos/logs reales. No se acepta cambiando `modo` de un doble ni con CI S2 verde.
Se exige suite real sin incidencias, procedencia comprobada, revisión conjunta e
integración autorizada. No se cierran EL2, EL3 ni el sprint con esta construcción
aislada; checklist conserva casillas abiertas y un registro de avance explícito.
