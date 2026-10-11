# Sprint 01 — primer recorrido verificable

## Objetivo

Desde un clon limpio, otro integrante puede iniciar API, PostgreSQL y Flutter,
consultar una plaza importada y buscar un fragmento de un PDF con texto, recibiendo
su página y fuente. Este sprint entrega recuperación real, no todavía generación
de respuestas RAG; la generación corresponde a S3 y no desaparece del MVP1.

Inicio y cierre: completar en planificación. Es un sprint semanal del equipo.
Responsable de coordinar los artefactos OpenSpec: Juan, con Elio para alcance.
Cambiar solo las casillas propias en `tasks.md`; coordinar contrato, Compose y
migraciones antes de editar. No se exige que cada integrante implemente todo el cambio.

## Backlog inicial y ramas

| ID local | Responsable | Entrega | Revisor | Rama preparada | Dependencia |
|---|---|---|---|---|---|
| S1-01 | Elio | Reconciliar DEDS/constitución y verificar muestra, fuentes y criterios | Henry | docs/s1-alcance-rag | Base compartida |
| S1-02 | Jonathan | Entorno PostgreSQL/pgvector + API, instrucciones de arranque y CI | Juan | chore/s1-entorno-ci | Contrato y rutas con Juan |
| S1-03 | Juan Josué | Contrato API, migraciones, importación mínima, listado/detalle y conexión RAG | Williams | feat/s1-api-plazas | Acuerdo de contrato; entorno para integrar |
| S1-04 | Henry | Un PDF: extracción con páginas, chunks, embeddings y recuperación probada | Juan | feat/s1-rag-pdf | Muestra; interfaz de persistencia acordada con Juan |
| S1-05 | Williams | Flutter mínimo con listado, detalle y búsqueda documental | Elio para UX; Juan para contrato | feat/s1-flutter-consulta | Contrato; endpoints reales para aceptar |

Son identificadores locales; no se han creado tickets Jira. Cada rama es la primera
tarea del sprint, no una rama permanente de persona. Abrir PR pequeños y dividir
si una rama supera tres días. Las tareas detalladas y verificaciones están en
`openspec/changes/sprint-01-base-plazas-rag/tasks.md`.

## Orden de integración

1. Revisar y fusionar la rama `docs/base-mvp1-rag-9-semanas` con la base común.
2. Elio confirma fuentes y Juan/Henry/Williams acuerdan entradas y salidas del contrato.
   Jonathan puede preparar el entorno en paralelo.
3. Integrar entorno, contrato y migraciones antes de los consumidores que dependen de ellos.
   Henry puede avanzar en extracción y pruebas aisladas; Williams en widgets con dobles
   de prueba hasta que lleguen endpoints. Esas pruebas no acreditan integración real.
4. Rebasar o fusionar main actualizado en las ramas dependientes; ejecutar sus pruebas.
   El rebase es local antes de publicar. En ramas ya publicadas preferir merge de main;
   evitar force-push y coordinar cualquier cambio de historia.
5. Demostrar el recorrido completo y registrar evidencia de otro integrante.

Las cinco ramas iniciales parten del mismo commit de la base, aunque su PR aún
no se haya fusionado. Para nuevas tareas, partir de main actualizado después de
integrar la base. Todos los PR de S1 apuntan a main; no fusionar una rama de trabajo
antes del PR base para mantener el orden de revisión.

## Cómo comenzar en una computadora propia

```bash
git clone https://github.com/WillimasRusbelths/WILLAKUY.git
cd WILLAKUY
git fetch origin
git switch --track origin/feat/s1-rag-pdf
```

Sustituir la última rama por la asignada en la tabla. Si ya existe el clon, revisar
`git status` y conservar cambios propios antes de cambiar de rama. GitHub requiere
acceso de colaborador; no hace falta un fork para integrantes con permiso de escritura.

Para OpenSpec, usar Node >=20.19.0 y la versión acordada:

```bash
npm install --global @fission-ai/openspec@1.14.1
openspec list --json
openspec status --change sprint-01-base-plazas-rag --json
```

En cloud usar el checkout existente y las instrucciones guardadas de arranque.
No ejecutar openspec init: las cuatro integraciones ya están en Git.
No pedir todavía que un agente implemente nueve semanas completas.

## Petición al agente de cada integrante

Copiar y sustituir nombre y sección, sin ampliar el sprint:

```text
Revisa rama, git status, AGENTS.md, openspec/config.yaml y todos los artefactos
del cambio sprint-01-base-plazas-rag. Soy Henry y trabajaré únicamente en la
sección S1-04 de tasks.md. Usa openspec-apply-change para esa sección.
Comprueba sus dependencias y acuerda interfaces antes de modificar archivos
compartidos. Implementa sus escenarios, ejecuta pruebas reales y registra evidencia.
No marques tareas ajenas ni implementes otros sprints. No hagas commit, push,
merge ni despliegue hasta que te lo pida después de revisar el diff.
```

Codex: `$openspec-apply-change`; Claude Code: `/opsx:apply`;
Antigravity y OpenCode: `/opsx-apply`. Elegir una herramienta por sesión; todas
leen el mismo cambio. No generar una propuesta nueva del mismo sprint por cada agente.

## Aceptación y seguimiento

- API comprueba conexión a la DB y comunica claramente indisponibilidad.
- Un cuadro pequeño de prueba importa una plaza con fuente y el cliente muestra su detalle.
- Un PDF conocido devuelve texto con página y URL verificables para una pregunta de referencia.
- No se generan enlaces, plazas ni embeddings ficticios en rutas de producción.
- Tests negativos cubren plaza no visible/vencida, PDF inválido o sin texto y fallo de servicios.
- PR revisados; pruebas aplicables en verde; un compañero reproduce el recorrido.
- Registro de cierre: commit, comandos, resultados, responsable de reproducción,
  enlaces a evidencia y pendientes. Estado inicial de todas las tareas: pendientes.

Cada persona planifica aproximadamente 4 h de entrega con pruebas/documentación,
1 h de coordinación/revisión y 1 h de reserva. Son estimaciones iniciales. Si no
alcanza, registrar qué criterio quedó pendiente y dividirlo; no marcar el sprint
completo sin la demostración ni cambiar el objetivo silenciosamente.
