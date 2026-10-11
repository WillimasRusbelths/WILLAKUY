# Sprint 01 — primer recorrido verificable

## Objetivo

Desde un clon limpio, otro integrante puede iniciar API, PostgreSQL y Flutter,
consultar una plaza importada y buscar un fragmento de un PDF con texto, recibiendo
su página y fuente. Este sprint entrega recuperación real, no todavía generación
de respuestas RAG; la generación se especificará en una entrega posterior del MVP1.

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

1. Confirmar que main contiene la base común del MVP1 con RAG.
2. Elio confirma fuentes y Juan/Henry/Williams acuerdan entradas y salidas del contrato.
   Jonathan puede preparar el entorno en paralelo.
3. Integrar entorno, contrato y migraciones antes de los consumidores que dependen de ellos.
   Henry puede avanzar en extracción y pruebas aisladas; Williams en widgets con dobles
   de prueba hasta que lleguen endpoints. Esas pruebas no acreditan integración real.
4. Rebasar o fusionar main actualizado en las ramas dependientes; ejecutar sus pruebas.
   El rebase es local antes de publicar. En ramas ya publicadas preferir merge de main;
   evitar force-push y coordinar cualquier cambio de historia.
5. Demostrar el recorrido completo y registrar evidencia de otro integrante.

Las cinco ramas iniciales parten de la misma base y deben sincronizarse con main.
Para nuevas tareas, partir de main actualizado. Todos los PR de S1 apuntan a main;
fusionar cada entrega después de que estén integradas sus dependencias.

## Cómo comenzar en una computadora propia

Cada integrante clona el repositorio completo en su computadora. Todos reciben
las mismas reglas, documentos e integraciones; la rama selecciona la tarea que
van a modificar. Cada uno usa sus propios accesos a GitHub y a su herramienta IA.

```bash
git clone https://github.com/WillimasRusbelths/WILLAKUY.git
cd WILLAKUY
git fetch origin
```

Después ejecutar solo la línea que corresponde al integrante:

| Integrante | Comando después de clonar | Sección de tasks.md |
|---|---|---|
| Elio | `git switch --track origin/docs/s1-alcance-rag` | S1-01, grupo 1 |
| Jonathan | `git switch --track origin/chore/s1-entorno-ci` | S1-02, grupo 3 |
| Juan Josué | `git switch --track origin/feat/s1-api-plazas` | S1-03, grupo 2 |
| Henry | `git switch --track origin/feat/s1-rag-pdf` | S1-04, grupo 4 |
| Williams | `git switch --track origin/feat/s1-flutter-consulta` | S1-05, grupo 5 |

Si la rama local ya existe, usar `git switch nombre-de-rama`. Si ya existe el clon,
revisar `git status` y conservar cambios propios antes de cambiar de rama. GitHub
requiere acceso de colaborador; no hace falta un fork para integrantes con permiso
de escritura. Tras cambiar, verificar la rama con `git branch --show-current`.

Antes de empezar o después de integrar una dependencia, con cambios propios
confirmados o guardados:

```bash
git fetch origin
git merge origin/main
```

Si hay conflictos, revisar los archivos con sus responsables, conservar ambos
trabajos cuando corresponda y ejecutar de nuevo las comprobaciones. No resolver
con reset hard, force-push o copiando toda la rama de un compañero encima de la propia.

## Qué hace exactamente cada integrante

### Elio — documentación y aceptación

1. Lee constitución, alcance y criterios del primer sprint; completa acuerdos del equipo.
2. Actualiza el DEDS/Overleaf para incluir RAG, registrando los puntos que siguen pendientes.
3. Consigue un cuadro de plazas y un PDF autorizado con fuente, título y página conocida;
   entrega a Juan y Henry ejemplos y preguntas cuyo resultado pueda comprobarse.
4. Revisa con Williams el recorrido mínimo de usuario y registra la aceptación.

Sus rutas principales son `docs/00-gestion/` y `docs/01-analisis-de-sistema/`.
No programa el backend ni necesita inventar datos institucionales para cerrar tareas.

### Juan Josué — API, contratos y datos

1. Empieza por `docs/api/openapi.yaml` y acuerda entradas/salidas con Henry y Williams.
2. Implementa FastAPI, configuración, salud y migraciones en `tecnologia/backend/`.
3. Añade importación CSV mínima, catálogo, listado, filtro y detalle con fuente y vigencia.
4. Cuando Henry entregue el paquete RAG, conecta la búsqueda documental y prueba endpoints.

Coordina las migraciones con Henry y el entorno con Jonathan. Entrega tests y
comandos reales de su módulo; no desarrolla por adelantado otros módulos.

### Henry — extracción y recuperación documental

1. Acuerda con Juan el paquete importable y la persistencia; comienza extracción
   por página con la muestra de Elio o un PDF sintético identificado.
2. Divide texto en fragmentos conservando documento, versión, página y fuente.
3. Configura embeddings reales e indexa/busca con PostgreSQL/pgvector.
4. Comprueba que una pregunta de referencia recupera la página esperada y prueba
   PDF inválido, corpus vacío, duplicados y fallos del modelo.

Trabaja en `tecnologia/rag/`. Esta sección entrega recuperación de evidencia;
la generación de respuestas se especifica por separado después de evaluar recuperación.

### Williams — Flutter y recorrido de consulta

1. Revisa el contrato con Juan y crea el proyecto Flutter en `tecnologia/app/`.
2. Implementa listado, filtro y detalle de plaza con enlace a fuente.
3. Implementa consulta documental y muestra fragmento, título, página y fuente.
4. Prueba carga, vacío, error y reintento; después conecta y demuestra con API real.

Puede avanzar con dobles en tests mientras llegan endpoints. La aceptación exige
datos de la API real. Elio revisa UX y Juan verifica contrato.

### Jonathan — entorno e integración

1. Coordina rutas y configuración con Juan y levanta primero PostgreSQL/pgvector.
2. Integra la API cuando esté disponible y documenta instalación, migraciones e ingestas
   en `tecnologia/infra/`, con configuración de ejemplo sin secretos.
3. Prepara CI en `.github/workflows/` para las pruebas reales que entrega cada autor.
4. Hace que otro integrante reproduzca arranque y consultas siguiendo la guía,
   registra fallos y corrige instrucciones.

Mantiene el entorno compartido; cada autor sigue siendo responsable de sus tests.
Las fechas, seguimiento y demostración del sprint se coordinan con Elio.

## Herramientas y preparación

Para OpenSpec, usar Node >=20.19.0 y la versión acordada:

```bash
npm install --global @fission-ai/openspec@1.14.1
openspec list --json
openspec status --change sprint-01-base-plazas-rag --json
```

En cloud usar el checkout existente y las instrucciones guardadas de arranque.
No ejecutar openspec init: las cuatro integraciones ya están en Git.
Pedir al agente únicamente la sección asignada del cambio activo.

Las versiones y comandos de Python, Docker y Flutter se documentan con los primeros
PR de implementación. Todavía no existen comandos de arranque del producto verificados.
Elio puede comenzar con Git/OpenSpec; los demás preparan las herramientas de su
módulo siguiendo las decisiones acordadas. Una integración de agente no instala
automáticamente Claude Code, OpenCode, Antigravity o Flutter en cada computadora.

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

## Entrega de una tarea

Revisar `git status` y el diff. Confirmar solo los archivos propios y las casillas
cuya evidencia se ejecutó. Ejemplo para Henry después de revisar su entrega:

```bash
git add -- tecnologia/rag openspec/changes/sprint-01-base-plazas-rag/tasks.md
git commit -m "feat(rag): recuperar fragmentos PDF con fuente y pagina"
git push
```

Abrir PR desde la rama asignada hacia main y describir qué cambia, comandos/pruebas
ejecutados y dependencias. El revisor de la tabla comprueba la entrega. Después de
integrar, los demás actualizan sus ramas con main antes de consumir el cambio.
Al terminar esta rama, la siguiente tarea usa una rama nueva desde main actualizado.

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
